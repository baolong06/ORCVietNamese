"""Run two visual OCR models immediately; prioritize ConvText once teacher targets exist."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

WORK=Path('/kaggle/working')
DATASET=Path('/kaggle/input/uit-hwdb-full-ocr-six-models')
ASSETS=Path('/kaggle/input/ocr-six-training-assets')
MODELS=('context_htr_v1','crnn_lstm_v1','crnn_gru_v1','cnn_tcn_v1','cnn_transformer_v1','htr_convtext_v1')
EXPECTED_CHECKPOINT_SHA256=None


def next_model(pending,teacher_ready):
    if teacher_ready and 'htr_convtext_v1' in pending:return 'htr_convtext_v1'
    return next((name for name in pending if name!='htr_convtext_v1'),None)


def archive_state(runs,target):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_STORED) as z:
        for path in runs.rglob('*'):
            if path.is_file() and path.suffix in ('.json','.pdparams'):z.write(path,path.relative_to(runs))
        source=runs.parent/'source'
        for path in source.glob('*.py'):z.write(path,'_frozen_source/'+path.name)


def release_input_copies(data_root,data):
    # Kaggle can wrap all /kaggle/working files into one output ZIP. Keep only
    # small logs/source and state.zip after every worker has checkpointed.
    shutil.rmtree(data_root)
    shutil.rmtree(data)


def dataset_folder(slug):
    direct=Path('/kaggle/input')/slug
    if direct.is_dir():return direct
    matches=[p for p in Path('/kaggle/input').rglob(slug) if p.is_dir()]
    if len(matches)!=1:raise ValueError('Kaggle input directory unavailable: '+slug)
    return matches[0]


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_checkpoint(path,expected):
    if expected is None:return
    if not path.is_file():raise ValueError('Required continuation checkpoint is missing')
    actual=sha(path)
    if actual!=expected:raise ValueError(f'Kaggle mounted a different checkpoint: expected {expected}, got {actual}')
    print('CHECKPOINT_VERIFIED '+json.dumps({'sha256':actual}),flush=True)


def publish(path,data):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(path)


def main():
    print('BOOTSTRAP_START',flush=True)
    subprocess.run([sys.executable,'-m','pip','install','--quiet','paddlepaddle-gpu==3.2.2',
        '-i','https://www.paddlepaddle.org.cn/packages/stable/cu126/'],check=True)
    subprocess.run([sys.executable,'-m','pip','install','--quiet','rapidfuzz','scipy','psutil','opencv-python-headless','Pillow'],check=True)
    import paddle
    gpu_info=subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],capture_output=True,text=True).stdout
    assert paddle.device.cuda.device_count()>=2 and 'T4' in gpu_info,'Two T4 GPUs required'
    source=WORK/'source';data_root=WORK/'dataset';data=WORK/'data';runs=WORK/'runs'
    source.mkdir(exist_ok=True);data_root.mkdir(exist_ok=True);runs.mkdir(exist_ok=True)
    assets=dataset_folder('ocr-six-training-assets');dataset=dataset_folder('uit-hwdb-ocr-packed-20261202')
    if (assets/'training_source.zip').is_file():
        with zipfile.ZipFile(assets/'training_source.zip') as z:z.extractall(source)
    else:shutil.copytree(assets/'training_source',source,dirs_exist_ok=True)
    manifests=dataset/'portable_manifests.zip.bin'
    if not manifests.is_file():manifests=assets/'portable_manifests.zip.bin'
    with zipfile.ZipFile(manifests) as z:z.extractall(WORK)
    for archive in dataset.glob('UIT_HWDB_*.zip.bin'):
        with zipfile.ZipFile(archive) as z:
            members=[name for name in z.namelist() if not name.startswith('__snapshot__/')]
            z.extractall(data_root,members)
    for path in data.glob('*.jsonl'):
        path.write_text(path.read_text().replace('@DATASET@',str(data_root)),encoding='utf-8')
    summary=json.loads((data/'summary.json').read_text())
    original=json.loads((assets/'original_data_summary.json').read_text())
    summary['source_files_sha256']=original['files_sha256']
    summary['files_sha256']={p.name:sha(p) for p in data.iterdir() if p.is_file() and p.name!='summary.json'}
    publish(data/'summary.json',summary)
    publish(WORK/'cloud_protocol.json',{'version':3,'models':list(MODELS),'gpu_devices':gpu_info,
        'parallel_models':2,'priority':'visual OCR first while teacher missing; ConvText next when ready',
        'source_sha256':{p.name:sha(p) for p in source.glob('*.py')},'data_summary_sha256':sha(data/'summary.json'),
        'total_images':summary['total_images'],'split_counts':summary['split_counts'],
        'word_epochs':5,'joint_epochs':60,'full_training_samples':True,'teacher_notebook_contains_key':False,
        'LLM_context_assisted_model':'htr_convtext_v1','five_baselines_use_LLM':False})
    # A subsequent session can attach the private checkpoint dataset.
    previous=Path('/kaggle/input/ocr-six-training-state/state.zip.bin')
    if not previous.exists():
        matches=list(Path('/kaggle/input').rglob('state.zip.bin'))
        if len(matches)==1:previous=matches[0]
    verify_checkpoint(previous,EXPECTED_CHECKPOINT_SHA256)
    if previous.exists():
        with zipfile.ZipFile(previous) as z:z.extractall(runs)
        frozen=runs/'_frozen_source'
        if frozen.is_dir():shutil.copytree(frozen,source,dirs_exist_ok=True)
        restored={name:json.loads((runs/name/'status.json').read_text())
                  for name in MODELS if (runs/name/'status.json').is_file()}
        print('CHECKPOINT_RESTORED '+json.dumps(restored),flush=True)
    teacher=assets/'teacher'
    if not teacher.exists() and (assets/'teacher.zip').exists():
        teacher=WORK/'teacher'
        with zipfile.ZipFile(assets/'teacher.zip') as z:z.extractall(teacher)
    os.environ['OMP_NUM_THREADS']='2';os.environ['OPENBLAS_NUM_THREADS']='2'
    active={};pending=list(MODELS);failed=[];started=time.monotonic()
    # Each invocation checkpoints at complete epochs before Kaggle's session limit.
    # One-hour checkpoint sessions let a refreshed teacher dataset enter the next
    # session promptly, without interrupting an epoch or resetting learned weights.
    budget=3600
    launched=[]
    while pending or active:
        free=[i for i in (0,1) if i not in active]
        for gpu in free:
            if not pending or time.monotonic()-started>budget:break
            name=next_model(pending,(teacher/'metadata.json').is_file())
            if name is None:break
            pending.remove(name);run=runs/name
            if (run/'result.json').exists() and json.loads((run/'result.json').read_text()).get('official_test_evaluated'):continue
            command=[sys.executable,str(source/'cloud_worker.py'),'--data',str(data),'--output',str(run),
                '--model-type',name,'--skip-thermal','--step-delay','0','--session-seconds','3600']
            if name=='htr_convtext_v1':command+=['--context-targets',str(teacher)]
            if (run/'latest_state.pdparams').exists():command+=['--resume']
            out=(WORK/(name+'.out.log')).open('a');err=(WORK/(name+'.err.log')).open('a')
            env={**os.environ,'CUDA_VISIBLE_DEVICES':str(gpu),'PYTHONIOENCODING':'utf-8'}
            proc=subprocess.Popen(command,stdout=out,stderr=err,env=env,cwd=source)
            active[gpu]=(name,proc,out,err);launched.append(name)
            print('MODEL_STARTED '+json.dumps({'model':name,'physical_gpu':gpu,'pid':proc.pid}),flush=True)
        for gpu,(name,proc,out,err) in list(active.items()):
            if proc.poll() is not None:
                out.close();err.close();del active[gpu]
                if proc.returncode not in (0,75):failed.append({'model':name,'exit_code':proc.returncode})
                print('MODEL_EXIT '+json.dumps({'model':name,'code':proc.returncode}),flush=True)
        snapshot={'status':'running','gpus':gpu_info,'order':list(MODELS),'launched':launched,'pending':pending,'failed':failed,
            'active':{str(gpu):{'model':name,'progress':json.loads((runs/name/'status.json').read_text()) if (runs/name/'status.json').exists() else {}}
                      for gpu,(name,_,_,_) in active.items()}}
        publish(WORK/'parallel_status.json',snapshot)
        print('PARALLEL_PROGRESS '+json.dumps(snapshot),flush=True)
        if failed:
            for _,proc,_,_ in active.values():proc.terminate()
            for _,proc,_,_ in active.values():proc.wait(timeout=30)
            archive_state(runs,WORK/'state.zip')
            release_input_copies(data_root,data)
            raise RuntimeError('Training worker failed; completed-epoch checkpoints retained')
        if not active and time.monotonic()-started>budget:break
        if not active and next_model(pending,(teacher/'metadata.json').is_file()) is None:break
        time.sleep(15)
    archive_state(runs,WORK/'state.zip')
    publish(WORK/'session_result.json',{'status':'checkpointed_session' if pending or any(not (runs/m/'result.json').exists() for m in MODELS) else 'training_completed',
        'models':list(MODELS),'first_model':launched[0] if launched else None,'parallel_slots':2,
        'evaluation_pending':any(not (runs/m/'test_results.json').exists() for m in MODELS),
        'convtext_waiting_for_teacher':not (teacher/'metadata.json').is_file()})
    release_input_copies(data_root,data)


if __name__=='__main__':main()
