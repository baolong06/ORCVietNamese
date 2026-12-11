"""Run four full image-only OCR experiments sequentially on one CUDA GPU."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import psutil

from baseline_models import BASELINES


def atomic(path, data):
    pending = path.with_suffix(path.suffix + '.pending')
    pending.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    pending.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--reference',type=Path,required=True)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    if args.output.exists() and not args.resume:
        raise ValueError('Suite exists; choose a new output or explicitly resume')
    args.output.mkdir(parents=True,exist_ok=args.resume)
    previous_path=args.output/'suite_status.json'
    if previous_path.exists():
        previous=json.loads(previous_path.read_text(encoding='utf-8'))
        try:
            process=psutil.Process(previous['pid'])
            if process.create_time()==previous.get('process_created'):
                raise ValueError('Suite supervisor is still running')
        except (psutil.NoSuchProcess,KeyError):
            pass
    identity={'pid':os.getpid(),'process_created':psutil.Process().create_time()}
    def status(state,**fields):
        atomic(previous_path,{'status':state,**identity,'updated_unix':time.time(),'llm':False,**fields})
    status('preparing')
    child=None
    try:
        reference=json.loads((args.reference/'provenance.json').read_text(encoding='utf-8'))
        source=Path(__file__).resolve().parent
        snapshot=args.output/'source'
        names=('train_htr.py','context_htr.py','baseline_models.py','htr_augmentation.py',
               'train_context_scratch.py','training_io.py','eval_htr.py','run_baseline_suite.py')
        source_hashes={name:digest(source/name) for name in names}
        hashes={name:digest(args.data/name) for name in reference['manifest_sha256']}
        if hashes!=reference['manifest_sha256']:
            raise ValueError('Suite data differs from the existing ContextHTR split')
        test_hash=digest(args.data/'test.tsv')
        if test_hash!=reference['data_summary']['test.tsv_sha256']:
            raise ValueError('Fixed historical test manifest differs')
        protocol={'version':1,'models':list(BASELINES),'data':str(args.data.resolve()),
            'reference_checkpoint_sha256':digest(args.reference/'best.pdparams'),
            'manifest_sha256':hashes,'test_manifest_sha256':test_hash,'source_sha256':source_hashes,
            'initialization':'random, independent for each architecture','seed':20261105,
            'word_epochs':5,'line_epochs':60,'minimum_line_epochs':20,'patience':12,
            'decoder':'greedy CTC','llm':False,'language_model':False,'smoke':args.smoke,
            'test_policy':'fixed historical 201-line test, read only after validation checkpoint selection; not a new independent test'}
        protocol_path=args.output/'protocol.json'
        if args.resume:
            if json.loads(protocol_path.read_text(encoding='utf-8'))!=protocol:
                raise ValueError('Resume protocol/source/data differs from the original suite')
        else:
            snapshot.mkdir()
            for name in names:
                shutil.copyfile(source/name,snapshot/name)
            shutil.copyfile(args.reference/'result.json',args.output/'reference_result.json')
            atomic(protocol_path,protocol)
        for model_type, metadata in BASELINES.items():
            run=args.output/model_type
            if not (run/'result.json').exists():
                command=[sys.executable,str(snapshot/'train_context_scratch.py'),'--data',str(args.data.resolve()),
                    '--output',str(run.resolve()),'--model-type',model_type]
                if args.smoke:
                    command+=['--smoke','--step-delay','0']
                if (run/'latest_state.pdparams').exists():
                    command+=['--resume']
                elif run.exists():
                    raise ValueError(f'Incomplete run without resume state: {model_type}; preserve it and start a new suite')
                status('training',model_type=model_type,label=metadata['label'])
                with (args.output/(model_type+'.out.log')).open('a',encoding='utf-8') as out, \
                     (args.output/(model_type+'.err.log')).open('a',encoding='utf-8') as err:
                    child=subprocess.Popen(command,stdout=out,stderr=err,
                        env={**os.environ,'PYTHONIOENCODING':'utf-8'},cwd=str(source.parent))
                    status('training',model_type=model_type,label=metadata['label'],child_pid=child.pid)
                    code=child.wait()
                if code:
                    raise RuntimeError(f'{model_type} trainer exited {code}; see per-model log')
            if args.smoke:
                continue
            test=run/'official_test_greedy.json'
            if not test.exists():
                status('evaluating',model_type=model_type)
                command=[sys.executable,str(snapshot/'eval_htr.py'),'--run',str(run.resolve()),
                    '--manifest',str((args.data/'test.tsv').resolve()),'--output',str(test.resolve()),'--batch-size','4']
                with (args.output/(model_type+'.out.log')).open('a',encoding='utf-8') as out, \
                     (args.output/(model_type+'.err.log')).open('a',encoding='utf-8') as err:
                    subprocess.run(command,stdout=out,stderr=err,check=True,cwd=str(source.parent))
            result=json.loads((run/'result.json').read_text(encoding='utf-8'))
            evaluated=json.loads(test.read_text(encoding='utf-8'))
            selected=json.loads((run/'best_metrics.json').read_text(encoding='utf-8'))
            if evaluated['provenance']['checkpoint_sha256']!=digest(run/'best.pdparams'):
                raise ValueError('Test and selected checkpoint identities differ')
            result.update(official_test_evaluated=True,official_test_metrics=evaluated['metrics'],
                          official_test_provenance=evaluated['provenance'],selected_epoch=selected['epoch'])
            atomic(run/'result.json',result)
            atomic(run/'deployment.json',{'model':model_type,'label':metadata['label'],
                'selected_epoch':selected['epoch'],'selected_stage':selected['stage'],
                'checkpoint_sha256':digest(run/'best.pdparams'),'decoder':'greedy CTC','llm_in_ocr':False})
            status('model_completed',model_type=model_type)
        status('smoke_completed' if args.smoke else 'completed',models=list(BASELINES))
    except BaseException as exc:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        status('interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error_type=type(exc).__name__,message=str(exc))
        raise


if __name__=='__main__':
    main()
