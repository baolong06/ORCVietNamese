"""Train all word images then every line and paragraph each epoch, without an LLM."""
import argparse
import gc
import json
import os
from pathlib import Path
import random
import sys
import time

import psutil

from train_htr import paddle,nn,np,batches,cool
from context_htr import model_from_provenance
from baseline_models import BASELINES
from full_corpus_runtime import datasets,forward,evaluate_all,normalized_ctc_loss
from train_context_scratch import atomic_json,save_training_state,restore_optimizer,epoch_lr,seed_epoch,sha256
from training_io import publish_status,replace_file


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--model-type',choices=['htr_convtext_v1','context_htr_v1',*BASELINES],required=True)
    parser.add_argument('--context-targets',type=Path)
    parser.add_argument('--context-weight',type=float,default=.05)
    parser.add_argument('--skip-thermal',action='store_true',help='Cloud-managed GPU without local thermal pauses')
    parser.add_argument('--session-seconds',type=int,default=0,help='Checkpoint-bound session budget; exit 75 after a full epoch')
    parser.add_argument('--stop-after-word',action='store_true',help='Pretrain words once, then checkpoint for joint continuation')
    parser.add_argument('--word-epochs',type=int,default=5)
    parser.add_argument('--joint-epochs',type=int,default=60)
    parser.add_argument('--seed',type=int,default=20261202)
    parser.add_argument('--max-temperature',type=int,default=80)
    parser.add_argument('--step-delay',type=float,default=.02)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args();sys.stdout.reconfigure(encoding='utf-8')
    if min(args.word_epochs,args.joint_epochs)<1:raise ValueError('Epoch budgets must be positive')
    if args.output.exists() and not args.resume:raise ValueError('Preserve the existing run; use a new output or --resume')
    if args.resume and (args.output/'status.json').exists():
        previous=json.loads((args.output/'status.json').read_text(encoding='utf-8'))
        try:
            process=psutil.Process(previous['pid'])
            if process.create_time()==previous.get('process_created'):raise ValueError('Trainer is still running')
        except (psutil.NoSuchProcess,KeyError):pass
    args.output.mkdir(parents=True,exist_ok=args.resume)
    identity={'pid':os.getpid(),'process_created':psutil.Process().create_time()}
    def status(state,**fields):publish_status(args.output/'status.json',{'status':state,**identity,'updated_unix':time.time(),
        'model_type':args.model_type,'llm':False,'full_corpus':True,**fields})
    status('preparing')
    try:
        if not paddle.is_compiled_with_cuda():raise RuntimeError('CUDA GPU required')
        paddle.set_device('gpu:0')
        summary=json.loads((args.data/'summary.json').read_text(encoding='utf-8'))
        if summary.get('version')!=2 or summary.get('excluded_images')!=0 or summary.get('total_images')!=119162:
            raise ValueError('Expected the fully accounted word/line/paragraph dataset snapshot')
        hashes={name:sha256(args.data/name) for name in summary['files_sha256']}
        if hashes!=summary['files_sha256']:raise ValueError('Dataset snapshot drift')
        alphabet=json.loads((args.data/'alphabet.json').read_text(encoding='utf-8'))
        encoding={c:i+1 for i,c in enumerate(alphabet)}
        random.seed(args.seed);np.random.seed(args.seed);paddle.seed(args.seed)
        model=model_from_provenance({'model_type':args.model_type,'alphabet':alphabet,'padding_mode':'masked'})
        config={k:str(v.resolve()) if isinstance(v,Path) else v for k,v in vars(args).items() if k!='resume'}
        source_names=('train_htr.py','context_htr.py','baseline_models.py','htr_augmentation.py',
                      'train_context_scratch.py','training_io.py','convtext_htr.py','paragraph_ctc.py','full_corpus_runtime.py','train_full_corpus.py')
        source_names+=('convtext_targets.py',)
        context_targets={}
        if args.model_type=='htr_convtext_v1':
            if not args.context_targets:raise ValueError('LLM train-only context targets required for ConvText')
            from convtext_targets import load_targets
            context_targets,teacher_metadata=load_targets(args.context_targets,summary)
        else:teacher_metadata=None
        provenance={'model_type':args.model_type,'padding_mode':'masked','alphabet':alphabet,'arguments':config,
            'initialization':'random; no checkpoint loaded','source_checkpoint':None,
            'parameters':sum(int(np.prod(p.shape)) for p in model.parameters()),'gpu':paddle.device.cuda.get_device_name(),
            'input_pipeline':'paragraph_row_ctc_v1','data_summary':summary,'manifest_sha256':hashes,
            'source_hashes':{name:sha256(Path(__file__).with_name(name)) for name in source_names},
            'decoder':'greedy CTC','llm':False,'language_model':False,'official_test_read':False,
            'normalization':'NFC and whitespace normalization, identical for all five models',
            'checkpoint_selection':'minimum macro CER over full word/line/paragraph validation, joint stage only'}
        provenance.update(llm_context_distillation=args.model_type=='htr_convtext_v1',
                          llm_used_for_training_targets=args.model_type=='htr_convtext_v1',
                          teacher_context=teacher_metadata,llm_required_at_inference=False)
        if args.resume:
            old=json.loads((args.output/'provenance.json').read_text(encoding='utf-8'))
            for key in ('model_type','arguments','manifest_sha256','source_hashes'):
                if old[key]!=provenance[key]:raise ValueError(f'Resume differs: {key}')
        else:
            atomic_json(args.output/'provenance.json',provenance)
            paddle.save(model.state_dict(),str(args.output/'random_initialization.pdparams'))
        optimizer=paddle.optimizer.AdamW(learning_rate=.0003,parameters=model.parameters(),weight_decay=.0001,grad_clip=nn.ClipGradByGlobalNorm(5.))
        scaler=paddle.amp.GradScaler(init_loss_scaling=128.)
        ctc=nn.CTCLoss(blank=0,reduction='none')
        progress={'completed':[],'history':[],'best_word_cer':1e9,'best_macro_cer':1e9}
        if args.resume:
            saved=paddle.load(str(args.output/'latest_state.pdparams'))
            model.set_state_dict(saved['model']);restore_optimizer(model,optimizer,saved)
            scaler.load_state_dict(saved['scaler']);progress=saved['progress']
        limit=2 if args.smoke else None
        session_started=time.monotonic()
        validation=datasets(args.data,'val',encoding,limit=limit)
        for phase,epochs in (('word',1 if args.smoke else args.word_epochs),('joint',1 if args.smoke else args.joint_epochs)):
            if phase=='joint' and args.stop_after_word:return 75
            if phase=='word' and any(p[0]=='joint' for p in progress['completed']):continue
            if phase=='joint' and not any(p[0]=='joint' for p in progress['completed']):
                model.set_state_dict(paddle.load(str(args.output/'best_word.pdparams')))
                optimizer=paddle.optimizer.AdamW(learning_rate=.0002,parameters=model.parameters(),weight_decay=.0001,grad_clip=nn.ClipGradByGlobalNorm(5.))
                scaler=paddle.amp.GradScaler(init_loss_scaling=128.)
            units=datasets(args.data,'train',encoding,augment=True,limit=limit)
            selected={'word':units['word']} if phase=='word' else {k:units[k] for k in ('line','paragraph')}
            counts={k:len(ds.rows) for k,ds in selected.items()}
            status('loading_training_images',stage=phase,counts=counts)
            for kind,ds in selected.items():
                if kind=='paragraph':continue
                for loaded,_ in enumerate(ds.loader.map(ds.get,range(len(ds.rows))),1):
                    if loaded%10000==0 or loaded==len(ds.rows):
                        status('loading_training_images',stage=phase,kind=kind,loaded=loaded,total=len(ds.rows),counts=counts)
                        print(json.dumps({'event':'image_preflight','kind':kind,'loaded':loaded,'total':len(ds.rows)}),flush=True)
            for epoch in range(1,epochs+1):
                if [phase,epoch] in progress['completed']:continue
                seed_epoch(args.seed,'word' if phase=='word' else 'line',epoch)
                schedule=[]
                for kind,ds in selected.items():
                    groups=([[i] for i in range(len(ds.rows))] if kind=='paragraph' else batches(ds,16 if kind=='word' else 4,True))
                    schedule.extend((kind,indices) for indices in groups)
                random.shuffle(schedule);model.train();optimizer.clear_grad()
                optimizer.set_lr(epoch_lr(.0003 if phase=='word' else .0002,epoch,epochs,1 if phase=='word' else 2))
                total=0.;seen=0;by_kind={k:0 for k in counts};started=time.monotonic();temperature=None
                accumulate=3 if phase=='word' else 2
                for step,(kind,indices) in enumerate(schedule,1):
                    if not args.skip_thermal and (step==1 or step%25==0):temperature=cool(args.max_temperature)
                    if (step-1)%accumulate==0:sample_weight=sum(len(batch) for _,batch in schedule[step-1:step-1+accumulate])
                    with paddle.amp.auto_cast(level='O1'):
                        if context_targets:model.context_predictions=[]
                        logits,labels,lengths,label_lengths=forward(model,kind,selected[kind],indices,len(alphabet)+1,True)
                    loss=normalized_ctc_loss(ctc,logits,labels,lengths,label_lengths,kind)
                    if context_targets:
                        from convtext_targets import auxiliary_loss
                        loss=loss+args.context_weight*auxiliary_loss(model.context_predictions,
                            [selected[kind].rows[i][0] for i in indices],context_targets)
                    if not bool(paddle.isfinite(loss).item()):raise FloatingPointError(f'Nonfinite CTC: {phase}/{epoch}/{kind}/{step}')
                    scaler.scale(loss*len(indices)/sample_weight).backward()
                    if step%accumulate==0 or step==len(schedule):
                        scaler.step(optimizer);scaler.update();optimizer.clear_grad()
                    total+=float(loss.item())*len(indices);seen+=len(indices);by_kind[kind]+=len(indices)
                    if args.step_delay:time.sleep(args.step_delay)
                    if step%50==0 or step==len(schedule):
                        record={'stage':phase,'epoch':epoch,'step':step,'steps':len(schedule),'loss':total/seen,
                            'seen_by_kind':by_kind,'expected_by_kind':counts,'seconds':round(time.monotonic()-started,1),
                            'gpu_temperature':temperature,'completed_epochs':len(progress['completed'])}
                        status('training',**record);print(json.dumps(record),flush=True)
                if by_kind!=counts:raise AssertionError('An epoch did not consume every training sample')
                status('validation',stage=phase,epoch=epoch,seen_by_kind=by_kind)
                val_units={'word':validation['word']} if phase=='word' else validation
                metrics=evaluate_all(model,val_units,alphabet,args.output/f'{phase}_{epoch:03d}_val.json')
                record={'stage':phase,'epoch':epoch,'train_loss':total/seen,'seen_by_kind':by_kind,
                        'validation':metrics['metrics'],'macro_cer':metrics['macro_cer'],'elapsed_seconds':time.monotonic()-started}
                if phase=='word' and metrics['metrics']['word']['cer']<progress['best_word_cer']:
                    progress['best_word_cer']=metrics['metrics']['word']['cer']
                    paddle.save(model.state_dict(),str(args.output/'best_word.pdparams'))
                if phase=='joint' and metrics['macro_cer']<progress['best_macro_cer']:
                    progress['best_macro_cer']=metrics['macro_cer']
                    paddle.save(model.state_dict(),str(args.output/'best.pdparams.pending'))
                    replace_file(args.output/'best.pdparams.pending',args.output/'best.pdparams')
                    atomic_json(args.output/'best_metrics.json',record)
                progress['completed'].append([phase,epoch]);progress['history'].append(record)
                save_training_state(args.output/'latest_state.pdparams',model,optimizer,scaler,progress)
                atomic_json(args.output/'history.json',progress['history'])
                status('epoch_completed',**record,completed_epochs=len(progress['completed']))
                print('EPOCH '+json.dumps(record),flush=True)
                if args.session_seconds and time.monotonic()-session_started>=args.session_seconds:
                    status('checkpointed_session',stage=phase,epoch=epoch,completed_epochs=len(progress['completed']))
                    return 75
            for ds in units.values():
                if hasattr(ds,'loader'):ds.loader.shutdown(wait=True)
            del units,selected;gc.collect();paddle.device.cuda.empty_cache()
        model.set_state_dict(paddle.load(str(args.output/'best.pdparams')))
        final=evaluate_all(model,validation,alphabet,args.output/'best_validation.json')
        single=evaluate_all(model,validation,alphabet,args.output/'best_single_validation.json',batch_size=1)
        batch_rows=json.loads((args.output/'best_validation.json').read_text(encoding='utf-8'))['results']
        single_rows=json.loads((args.output/'best_single_validation.json').read_text(encoding='utf-8'))['results']
        mismatches=0
        for kind in batch_rows:
            lookup={r['image']:r['prediction'] for r in single_rows[kind]['predictions']}
            mismatches+=sum(lookup[r['image']]!=r['prediction'] for r in batch_rows[kind]['predictions'])
        if mismatches:raise RuntimeError(f'Batch/single prediction mismatch: {mismatches}')
        result={'status':'completed','full_corpus':True,'smoke':args.smoke,'llm':False,'language_model':False,
                'word_epochs_completed':sum(p[0]=='word' for p in progress['completed']),
                'joint_epochs_completed':sum(p[0]=='joint' for p in progress['completed']),
                'validation_by_kind':final['metrics'],'validation_macro_cer':final['macro_cer'],
                'batch_single_mismatches':mismatches,'best_single_validation':single['metrics']['line'],
                'checkpoint_sha256':sha256(args.output/'best.pdparams'),'official_test_evaluated':False}
        result.update(llm_context_distillation=bool(context_targets),llm_required_at_inference=False)
        atomic_json(args.output/'result.json',result);status('completed',**{k:v for k,v in result.items() if k!='status'})
    except BaseException as exc:
        status('interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error_type=type(exc).__name__,message=str(exc));raise


if __name__=='__main__':sys.exit(main() or 0)
