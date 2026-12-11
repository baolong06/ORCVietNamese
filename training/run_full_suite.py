"""Train and supervise five word/line/paragraph OCR models on a single local GPU."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import psutil
from train_context_scratch import atomic_json,sha256
from training_io import read_json,publish_status

MODELS=('context_htr_v1','crnn_lstm_v1','crnn_gru_v1','cnn_tcn_v1','cnn_transformer_v1')


read=read_json


def stop_tree(process):
    try:
        parent=psutil.Process(process.pid);children=parent.children(recursive=True)
        for child in reversed(children):
            try:child.terminate()
            except psutil.NoSuchProcess:pass
        parent.terminate()
        _,alive=psutil.wait_procs(children+[parent],timeout=8)
        for item in alive:item.kill()
    except psutil.NoSuchProcess:pass


def notify(output,source,title,message):
    if os.name!='nt':return
    process=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
        str(source/'notify_training.ps1'),'-Title',title,'-Message',message],capture_output=True,text=True,
        creationflags=subprocess.CREATE_NO_WINDOW)
    atomic_json(output/'notification_status.json',{'attempted':True,'accepted':process.returncode==0,
        'exit_code':process.returncode,'event':title,'time':time.time()})


def final_report(root):
    table=['# Full word / line / paragraph OCR comparison','',
        'All five models trained from random initialization. Greedy CTC; no LLM or language-model correction.','',
        '| Model | Level | Val CER | Val WER | Test CER | Test WER |','|---|---|---:|---:|---:|---:|']
    for name in MODELS:
        result=read(root/name/'result.json')
        if not result.get('official_test_evaluated'):raise ValueError(f'Missing final result: {name}')
        for kind in ('word','line','paragraph'):
            val,test=result['validation_by_kind'][kind],result['test_by_kind'][kind]
            table.append(f"| {name} | {kind} | {val['cer']:.4%} | {val['wer']:.4%} | {test['cer']:.4%} | {test['wer']:.4%} |")
    table+=['','Paragraph recognition uses explicit image-only line segmentation and full paragraph CTC.',
            'The test includes historical heldout sources and overlaps; it is not a newly collected independent test.']
    (root/'FULL_REPORT.md').write_text('\n'.join(table)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args();sys.stdout.reconfigure(encoding='utf-8')
    if args.output.exists() and not args.resume:raise ValueError('Suite exists; preserve it or explicitly resume')
    args.output.mkdir(parents=True,exist_ok=args.resume)
    status_path=args.output/'suite_status.json';previous=read(status_path)
    try:
        proc=psutil.Process(previous['pid'])
        if proc.create_time()==previous.get('process_created'):raise ValueError('A supervisor is already running')
    except (psutil.NoSuchProcess,KeyError):pass
    identity={'pid':os.getpid(),'process_created':psutil.Process().create_time()}
    current_model=None;child=None
    def status(state,**fields):
        publish_status(status_path,{'status':state,**identity,'updated_unix':time.time(),'model_type':current_model,
            'full_corpus':True,'llm':False,**fields})
    def execute(command,out,err,phase):
        nonlocal child
        with out.open('a',encoding='utf-8') as stdout,err.open('a',encoding='utf-8') as stderr:
            child=subprocess.Popen(command,stdout=stdout,stderr=stderr,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
            previous_signature=None
            while child.poll() is None:
                progress=read(args.output/current_model/'status.json')
                status(phase,child_pid=child.pid,model_progress=progress)
                signature=tuple(progress.get(k) for k in ('status','stage','epoch','step','loaded'))
                if signature!=previous_signature:
                    try:
                        with (args.output/'watch_log.jsonl').open('a',encoding='utf-8') as watcher:
                            watcher.write(json.dumps({'time':time.time(),'model':current_model,'progress':progress},ensure_ascii=False)+'\n')
                    except OSError as exc:
                        print(f'WATCH_LOG_WARNING {type(exc).__name__}',file=sys.stderr,flush=True)
                    previous_signature=signature
                # Background supervisor heartbeat, not a scheduled Codex automation.
                time.sleep(10 if not args.smoke else 1)
            if child.returncode:raise RuntimeError(f'{current_model} {phase} exited {child.returncode}; see per-model logs')
    if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        source=Path(__file__).resolve().parent;snapshot=args.output/'source'
        names=('train_htr.py','context_htr.py','baseline_models.py','htr_augmentation.py','train_context_scratch.py',
               'paragraph_ctc.py','full_corpus_runtime.py','train_full_corpus.py','eval_full_corpus.py','run_full_suite.py')
        names+=('notify_training.ps1','training_io.py')
        summary=read(args.data/'summary.json')
        if summary.get('total_images')!=119162 or summary.get('excluded_images')!=0:raise ValueError('Full snapshot required')
        protocol={'version':2,'models':list(MODELS),'full_corpus':True,'data':str(args.data.resolve()),
            'dataset_summary':summary,'manifest_sha256':summary['files_sha256'],'data_summary_sha256':sha256(args.data/'summary.json'),
            'source_sha256':{name:sha256(source/name) for name in names},'smoke':args.smoke,
            'word_epochs':5,'joint_epochs':60,'fixed_epochs':True,'seed':20261202,'initialization':'random for all five models',
            'llm':False,'language_model':False,'checkpoint_selection':'full three-unit validation macro CER',
            'input_pipeline':'paragraph_row_ctc_v1'}
        if args.resume:
            if read(args.output/'protocol.json')!=protocol:raise ValueError('Resume source/data/protocol changed')
        else:
            snapshot.mkdir()
            for name in names:shutil.copyfile(source/name,snapshot/name)
            atomic_json(args.output/'protocol.json',protocol)
        for current_model in MODELS:
            run=args.output/current_model;result=read(run/'result.json')
            if not result:
                command=[sys.executable,str(snapshot/'train_full_corpus.py'),'--data',str(args.data.resolve()),
                         '--output',str(run.resolve()),'--model-type',current_model]
                if args.smoke:command+=['--smoke','--step-delay','0']
                if (run/'latest_state.pdparams').exists():command+=['--resume']
                elif run.exists():raise ValueError(f'Incomplete run without an epoch checkpoint: {current_model}')
                status('training')
                execute(command,args.output/(current_model+'.out.log'),args.output/(current_model+'.err.log'),'training')
                result=read(run/'result.json')
            if args.smoke:continue
            evaluated=run/'test_results.json'
            if not evaluated.exists():
                status('evaluating')
                execute([sys.executable,str(snapshot/'eval_full_corpus.py'),'--run',str(run.resolve()),'--data',str(args.data.resolve()),
                         '--output',str(evaluated.resolve())],args.output/(current_model+'.out.log'),args.output/(current_model+'.err.log'),'evaluating')
            test=read(evaluated);selected=read(run/'best_metrics.json')
            checksum=sha256(run/'best.pdparams')
            if test['provenance']['checkpoint_sha256']!=checksum:raise ValueError('Test checkpoint identity mismatch')
            result.update(test_by_kind=test['metrics'],test_macro_cer=test['macro_cer'],official_test_evaluated=True,
                          test_provenance=test['provenance'],selected_epoch=selected['epoch'])
            atomic_json(run/'result.json',result)
            atomic_json(run/'deployment.json',{'model':current_model,'selected_epoch':selected['epoch'],
                'checkpoint_sha256':checksum,'input_pipeline':'paragraph_row_ctc_v1','decoder':'greedy CTC','llm_in_ocr':False})
            status('model_completed')
        if not args.smoke:final_report(args.output)
        status('smoke_completed' if args.smoke else 'completed',models=list(MODELS))
        if not args.smoke:
            try:
                notify(args.output,snapshot,'OCR training completed',
                       'All 5 word, line and paragraph models completed. Final results: '+str(args.output/'FULL_REPORT.md'))
            except Exception as exc:
                print(f'NOTIFICATION_WARNING {type(exc).__name__}',file=sys.stderr,flush=True)
    except BaseException as exc:
        if child is not None and child.poll() is None:stop_tree(child)
        status('interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error_type=type(exc).__name__,message=str(exc))
        if not args.smoke:
            try:notify(args.output,Path(__file__).resolve().parent,'OCR training needs attention',str(exc))
            except Exception:pass
        raise
    finally:
        if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


if __name__=='__main__':main()
