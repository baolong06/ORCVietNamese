"""Monitor private Kaggle runs, preserve checkpoints and dispatch continuation sessions.

Only a completed, validated teacher artifact enables ConvText. Keys are read by
the separate local teacher builder and are never packaged or sent to Kaggle.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile
import re
import psutil
from output_recovery import recover_output


KERNEL='bolong0916/ocr-six-parallel-t4'


def stop_local_after_cloud_verified(root):
    record=root/'local_migration.json'
    if record.exists():return
    stream=root/'kaggle-live.log'
    if not stream.exists():return
    with stream.open('rb') as file:
        file.seek(max(0,stream.stat().st_size-100000))
        lines=file.read().decode('utf-8',errors='replace').splitlines()
    proof=None
    for line in reversed(lines):
        if line.startswith('PARALLEL_PROGRESS '):
            try:
                value=json.loads(line[len('PARALLEL_PROGRESS '):]);active=value.get('active',{})
                if len(active)==2 and all(v.get('progress',{}).get('step',0)>0 for v in active.values()):proof=value;break
            except ValueError:continue
    if proof is None:return
    local=root.parent/'ocr-full-suite-20261202'
    status_path=local/'suite_status.json'
    previous=json.loads(status_path.read_text(encoding='utf-8'))
    try:
        process=psutil.Process(previous['pid'])
        if process.create_time()!=previous.get('process_created') or not any('run_full_suite.py' in x for x in process.cmdline()):return
        children=process.children(recursive=True)
        process.terminate()
        for child in reversed(children):
            try:child.terminate()
            except psutil.NoSuchProcess:pass
        _,alive=psutil.wait_procs([process]+children,timeout=10)
        for item in alive:item.kill()
    except psutil.NoSuchProcess:pass
    previous.update(status='interrupted',updated_unix=time.time(),message='Superseded by verified two-model Kaggle training; local complete-epoch checkpoints retained.')
    publish(status_path,previous)
    publish(record,{'time':time.time(),'two_cloud_workers_verified':proof,'local_checkpoint_directory':str(local),
                    'checkpoints_preserved':True})


def command(args,cwd=None,timeout=180):
    process=subprocess.Popen(['kaggle',*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             text=True,encoding='utf-8',errors='replace',
                             env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    try:
        stdout,stderr=process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # Windows CLI launchers can leave the actual uploader as a child.
        # Stop the whole upload before starting another attempt.
        try:
            children=psutil.Process(process.pid).children(recursive=True)
            for child in reversed(children):
                try:child.kill()
                except psutil.NoSuchProcess:pass
        except psutil.NoSuchProcess:pass
        process.kill()
        stdout,stderr=process.communicate()
        return 124,stdout+stderr+f'\nKaggle command timed out after {timeout} seconds.\n'
    output=stdout+stderr
    rejected=any(text in output for text in ('Kernel push error:','not valid dataset sources','Dataset creation error:'))
    return (process.returncode or (1 if rejected else 0)),output


def publish(path,data):
    pending=path.with_suffix('.tmp');pending.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');pending.replace(path)


def dataset_snapshot(slug):
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate()
    return json.loads(api.dataset_status(slug,format='json'))


def wait_dataset_ready(slug, attempts=30, delay=20, minimum_version=0):
    """Wait for Kaggle's asynchronous dataset version operation to settle."""
    last=''
    for _ in range(attempts):
        try:
            snapshot=dataset_snapshot(slug);last=json.dumps(snapshot)
            if (snapshot.get('status')=='ready'
                    and snapshot.get('current_version_number',0)>=minimum_version):
                return snapshot['current_version_number']
        except Exception as exc:
            last=f'{type(exc).__name__}: {exc}'
        time.sleep(delay)
    raise RuntimeError(f'Dataset {slug} did not become ready: {last.strip()}')


def continuation_spec(spec,state_version,assets_version):
    versions={'bolong0916/ocr-six-training-state':state_version,
              'bolong0916/ocr-six-training-assets':assets_version}
    sources=[]
    for source in spec['dataset_sources']:
        base='/'.join(source.split('/')[:2])
        sources.append(f'{base}/{versions.pop(base)}' if base in versions else source)
    sources.extend(f'{base}/{version}' for base,version in versions.items())
    return {**spec,'dataset_sources':sources}


def checkpoint_sha256(path):
    digest=hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda:source.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def package_checkpoint(source,target):
    """Compress transport bytes while retaining every checkpoint member."""
    pending=target.with_suffix('.pending')
    with zipfile.ZipFile(source) as original, \
            zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as packed:
        for member in original.infolist():
            if member.is_dir():
                packed.writestr(member.filename,b'')
                continue
            with original.open(member) as src,packed.open(member.filename,'w') as dst:
                shutil.copyfileobj(src,dst,1024*1024)
    pending.replace(target)


def upload_checkpoint(operation,folder,minimum_version,status_path,attempts=4):
    slug='bolong0916/ocr-six-training-state'
    for attempt in range(1,attempts+1):
        publish(status_path,{'status':'uploading_checkpoint','updated_unix':time.time(),'kernel':KERNEL,
                            'attempt':attempt,'checkpoint_bytes':(folder/'state.zip.bin').stat().st_size,
                            'teacher_uploaded':True})
        code,response=command(operation,cwd=folder,timeout=900)
        (folder/'upload_status.txt').write_text(response,encoding='utf-8')
        if not code:return wait_dataset_ready(slug,minimum_version=minimum_version)
        # A timeout may occur after the service accepted a version. Check it
        # before uploading the same checkpoint again.
        try:
            current=dataset_snapshot(slug)
            if current.get('current_version_number',0)>=minimum_version:
                return wait_dataset_ready(slug,minimum_version=minimum_version)
        except Exception:pass
        publish(status_path,{'status':'retrying_checkpoint_upload','updated_unix':time.time(),
                            'kernel':KERNEL,'attempt':attempt,'last_exit_code':code,
                            'checkpoints_saved':True,'teacher_uploaded':True})
        if attempt<attempts:time.sleep(30)
    raise RuntimeError('Checkpoint upload failed after retries; local state preserved')


def submit_continuation(metadata,status_path,log_path):
    attempt=0
    while True:
        attempt+=1
        code,response=command(['kernels','push','-p',str(metadata.parent),'--accelerator','NvidiaTeslaT4'])
        log_path.write_text(response,encoding='utf-8')
        if not code:return response
        text=response.lower()
        capacity=any(term in text for term in ('quota','maximum batch gpu session','resource exhausted'))
        network=code==124 or any(term in text for term in (
            'getaddrinfo failed','nameresolutionerror','failed to resolve','connectionerror',
            'connection reset','connection aborted','readtimeout','connecttimeout','maxretryerror',
            '500 server error','502 server error','503 server error','504 server error',
            'temporarily unavailable','remote end closed connection','temporary failure in name resolution'))
        if network:
            # A lost response can follow a successful push. Inspect the remote
            # session before retrying so reconnecting does not submit twice.
            status_code,remote=command(['kernels','status',KERNEL])
            if not status_code and any(term in remote for term in ('RUNNING','QUEUED')):
                log_path.write_text(response+'\nSubmission recovered from remote status:\n'+remote,encoding='utf-8')
                return remote
        if capacity or network:
            publish(status_path,{'status':'waiting_gpu_capacity' if capacity else 'retrying_submission',
                    'updated_unix':time.time(),'kernel':KERNEL,'attempt':attempt,
                    'message':response[-4000:].strip(),'checkpoints_saved':True,'teacher_uploaded':True})
            time.sleep(60)
            continue
        publish(status_path,{'status':'needs_repair','updated_unix':time.time(),'kernel':KERNEL,
                'message':response[-4000:].strip(),'checkpoints_saved':True,'teacher_uploaded':True})
        raise RuntimeError('Continuation submission failed; inspect the saved push response')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace',type=Path,required=True)
    parser.add_argument('--project',type=Path,required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--recover-output',type=Path,help='Already downloaded output from the current completed session')
    args=parser.parse_args();root=args.workspace;state=root/'manager_status.json'
    metadata=root/'kernel/kernel-metadata.json';iteration=0
    teacher_uploaded=state.exists() and json.loads(state.read_text()).get('teacher_uploaded',False)
    seen_version=max((int(p.name.rsplit('-',1)[1]) for p in root.glob('session-output-*')
                      if p.is_dir() and p.name.rsplit('-',1)[1].isdigit()),default=0)
    while True:
        iteration+=1
        code,status=command(['kernels','status',KERNEL])
        stop_local_after_cloud_verified(root)
        publish(state,{'status':'monitoring','iteration':iteration,'updated_unix':time.time(),'kernel':KERNEL,
                       'remote_status':status.strip(),'teacher_uploaded':teacher_uploaded})
        (root/'latest_kaggle_status.txt').write_text(status,encoding='utf-8')
        if code:
            time.sleep(60);continue
        # A supplied recovery folder only applies while that session is done.
        # Reusing it after a newer running session finishes would rewind weights.
        if 'RUNNING' in status or 'QUEUED' in status:
            args.recover_output=None
        teacher=root/'teacher-context/metadata.json'
        if teacher.is_file() and not teacher_uploaded:
            result=subprocess.run([sys.executable,str(args.project/'training/kaggle/build_assets.py'),'--data',str(args.data),
                '--output',str(root/'assets'),'--teacher',str(teacher.parent)],capture_output=True,text=True)
            if result.returncode:raise RuntimeError('Could not package validated teacher targets')
            code,response=command(['datasets','version','-p','.','-m','Add completed train-only LLM context targets','--quiet'],cwd=root/'assets',timeout=600)
            if not code:teacher_uploaded=True
            (root/'teacher_upload_status.txt').write_text(response,encoding='utf-8')
            if teacher_uploaded:
                wait_dataset_ready('bolong0916/ocr-six-training-assets')
        if 'COMPLETE' in status or 'ERROR' in status or 'CANCEL' in status or 'FAILED' in status:
            publish(state,{'status':'recovering_outputs','updated_unix':time.time(),'kernel':KERNEL,
                           'teacher_uploaded':teacher_uploaded})
            # Read the specific completed version's outputs before starting another.
            if not args.recover_output:seen_version+=1
            output=args.recover_output if args.recover_output else root/f'session-output-{seen_version:03d}'
            recovered_locally=args.recover_output is not None
            args.recover_output=None
            output.mkdir(exist_ok=True)
            if not recovered_locally:
                code,response=command(['kernels','output',KERNEL,'-p',str(output),'--file-pattern',
                    '_output_.*[.]zip|state.zip|parallel_status.json|session_result.json|.*log|source/.*[.]py'],timeout=1800)
                (output/'download_status.txt').write_text(response,encoding='utf-8')
            recover_output(output)
            session_file=output/'session_result.json';checkpoint=output/'state.zip'
            session=json.loads(session_file.read_text()) if session_file.exists() else {}
            if session.get('status')=='training_completed' and not session.get('evaluation_pending',True):
                publish(state,{'status':'completed','updated_unix':time.time(),'outputs':str(output),'kernel':KERNEL})
                if os.name=='nt':
                    subprocess.run(['powershell.exe','-NoProfile','-File',str(args.project/'training/notify_training.ps1'),
                        '-Title','Kaggle OCR completed','-Message','All six OCR models completed training and evaluation.'],capture_output=True)
                break
            if not checkpoint.exists():
                publish(state,{'status':'needs_repair','updated_unix':time.time(),'outputs':str(output),
                               'message':'Run failed before checkpoint output; inspect logs before retrying.'})
                break
            frozen_source=output/'source'
            source_files=list(frozen_source.glob('*.py'))
            if len(source_files)<12:
                publish(state,{'status':'needs_repair','updated_unix':time.time(),'outputs':str(output),
                               'message':'Checkpoint preserved but complete source snapshot missing; do not bypass resume identity checks.'})
                break
            with zipfile.ZipFile(root/'assets/training_source.zip','w',zipfile.ZIP_DEFLATED) as archive:
                for path in source_files:archive.write(path,path.name)
            # Use the previous session's exact trainer implementation when the
            # teacher dataset is refreshed; avoid silent source drift on resume.
            assets_slug='bolong0916/ocr-six-training-assets'
            assets_before=wait_dataset_ready(assets_slug)
            asset_code,asset_response=command(['datasets','version','-p','.','-m',
                'Preserve checkpoint trainer source for continuation','--quiet'],cwd=root/'assets',timeout=600)
            if asset_code:
                time.sleep(30)
                asset_code,asset_response=command(['datasets','version','-p','.','-m',
                    'Preserve checkpoint trainer source for continuation (retry)','--quiet'],cwd=root/'assets',timeout=600)
            if asset_code:raise RuntimeError('Could not publish frozen continuation source')
            assets_version=wait_dataset_ready(assets_slug,minimum_version=assets_before+1)
            state_dir=root/'state-dataset';state_dir.mkdir(exist_ok=True)
            publish(state,{'status':'uploading_checkpoint','updated_unix':time.time(),'kernel':KERNEL,
                           'checkpoint_bytes':checkpoint.stat().st_size,'teacher_uploaded':teacher_uploaded})
            package_checkpoint(checkpoint,state_dir/'state.zip.bin')
            state_meta=state_dir/'dataset-metadata.json'
            state_meta.write_text(json.dumps({'title':'OCR Six Training State','id':'bolong0916/ocr-six-training-state','licenses':[{'name':'other'}]}))
            state_slug='bolong0916/ocr-six-training-state'
            status_code,_=command(['datasets','status',state_slug])
            state_before=wait_dataset_ready(state_slug) if not status_code else 0
            operation=['datasets','version','-p','.','-m',f'Checkpoint session {seen_version}','--quiet'] if not status_code else ['datasets','create','-p','.','--quiet']
            state_version=upload_checkpoint(operation,state_dir,state_before+1,state)
            spec=continuation_spec(json.loads(metadata.read_text()),state_version,assets_version)
            metadata.write_text(json.dumps(spec,indent=2))
            expected=checkpoint_sha256(state_dir/'state.zip.bin')
            runner=(args.project/'training/kaggle/run_parallel.py').read_text(encoding='utf-8')
            runner,count=re.subn(r'^EXPECTED_CHECKPOINT_SHA256=.*$',
                                f'EXPECTED_CHECKPOINT_SHA256={expected!r}',runner,flags=re.MULTILINE)
            if count!=1:raise RuntimeError('Checkpoint verification constant missing from runner')
            (metadata.parent/spec['code_file']).write_text(runner,encoding='utf-8')
            publish(root/'continuation_identity.json',{'state_version':state_version,
                    'assets_version':assets_version,'checkpoint_sha256':expected,
                    'source_output':str(output),'dataset_sources':spec['dataset_sources']})
            publish(state,{'status':'submitting_continuation','updated_unix':time.time(),'kernel':KERNEL,
                           'checkpoints_saved':True,'teacher_uploaded':teacher_uploaded})
            submit_continuation(metadata,state,root/f'push-session-{seen_version+1:03d}.txt')
            publish(state,{'status':'continuation_submitted','updated_unix':time.time(),'kernel':KERNEL,
                           'checkpoints_saved':True,'teacher_uploaded':teacher_uploaded})
        time.sleep(60)


if __name__=='__main__':main()
