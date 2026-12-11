"""Continuously read the five-model training logs and maintain a local progress report."""
import argparse
import json
from pathlib import Path
import sys
import time

import psutil
from training_io import read_json,publish_status

MODELS=('context_htr_v1','crnn_lstm_v1','crnn_gru_v1','cnn_tcn_v1','cnn_transformer_v1')


read=read_json


def tail(path):
    try:
        with path.open('rb') as stream:
            stream.seek(max(0,path.stat().st_size-4096))
            return stream.read().decode('utf-8',errors='replace')[-2500:]
    except OSError:return ''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite',type=Path,required=True)
    parser.add_argument('--interval',type=int,default=10)
    args=parser.parse_args()
    identity={'pid':psutil.Process().pid,'process_created':psutil.Process().create_time()}
    old=read(args.suite/'monitor_status.json')
    try:
        previous=psutil.Process(old['pid'])
        if previous.create_time()==old.get('process_created'):raise ValueError('Log monitor already running')
    except (psutil.NoSuchProcess,KeyError):pass
    previous_signature=None
    while True:
        suite=read(args.suite/'suite_status.json');models=[]
        active=suite.get('model_type')
        for name in MODELS:
            state=read(args.suite/name/'status.json');result=read(args.suite/name/'result.json')
            model_status=state.get('status','queued')
            if suite.get('status') in ('failed','interrupted') and active==name:model_status=suite['status']
            models.append({'model':name,'status':model_status,'stage':state.get('stage'),
                'epoch':state.get('epoch'),'step':state.get('step'),'steps':state.get('steps'),
                'completed':bool(result.get('official_test_evaluated'))})
        stdout=tail(args.suite/(str(active)+'.out.log'));stderr=tail(args.suite/(str(active)+'.err.log'))
        alive=False
        try:
            process=psutil.Process(suite['pid']);alive=process.is_running() and process.create_time()==suite.get('process_created')
        except (psutil.NoSuchProcess,KeyError):pass
        value={**identity,'updated_unix':time.time(),'status':suite.get('status','preparing'),
            'supervisor_alive':alive,'models':models,'active_model':active,
            'stdout_tail':stdout,'stderr_tail':stderr,'traceback_in_log':'Traceback (most recent call last)' in stderr}
        publish_status(args.suite/'monitor_status.json',value)
        signature=(active,stdout,stderr,suite.get('status'))
        if signature!=previous_signature:
            try:
                with (args.suite/'log_monitor_history.jsonl').open('a',encoding='utf-8') as log:
                    log.write(json.dumps(value,ensure_ascii=False)+'\n')
            except OSError as exc:
                print(f'MONITOR_LOG_WARNING {type(exc).__name__}',file=sys.stderr,flush=True)
            previous_signature=signature
        report=['# Full-corpus OCR training progress','',f"Queue: {suite.get('status','preparing')}",'',
            '| Model | Status | Stage | Epoch | Step |','|---|---|---|---:|---:|']
        for row in models:
            report.append(f"| {row['model']} | {row['status']} | {row['stage'] or '—'} | {row['epoch'] or '—'} | {str(row['step'])+'/'+str(row['steps']) if row['step'] else '—'} |")
        report+=['','All five: word + line + paragraph. No LLM.','',
                 'Completion results: FULL_REPORT.md. Windows completion/error notification is sent by the supervisor.']
        try:
            (args.suite/'PROGRESS.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
        except OSError as exc:
            print(f'PROGRESS_WRITE_WARNING {type(exc).__name__}',file=sys.stderr,flush=True)
        if suite.get('status') in ('completed','failed','interrupted') or not alive:break
        time.sleep(args.interval)


if __name__=='__main__':main()
