"""Reconnect Kaggle live logs across checkpoint sessions and save a bounded tail."""
import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time
import psutil


def stop_stream(process):
    try:
        parent=psutil.Process(process.pid)
        children=parent.children(recursive=True)
        for child in reversed(children):
            try:child.terminate()
            except psutil.NoSuchProcess:pass
        parent.terminate()
    except psutil.NoSuchProcess:pass
    try:process.wait(timeout=10)
    except subprocess.TimeoutExpired:process.kill()


def read_lines(stream,events):
    try:
        for line in stream:events.put(line)
    finally:events.put(None)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace',type=Path,required=True)
    args=parser.parse_args();root=args.workspace
    kernel='bolong0916/ocr-six-parallel-t4'
    while True:
        process=subprocess.Popen(['kaggle','kernels','logs',kernel,'--follow'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            text=True,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        tail=[];events=queue.Queue();last_activity=time.monotonic()
        reader=threading.Thread(target=read_lines,args=(process.stdout,events),daemon=True)
        reader.start()
        while True:
            try:line=events.get(timeout=15)
            except queue.Empty:
                # The SSE endpoint can stay attached to a completed session.
                # Reconnect an idle stream so later kernels remain observable.
                if time.monotonic()-last_activity>=120:
                    stop_stream(process)
                    (root/'log_stream_status.json').write_text(json.dumps({
                        'status':'reconnecting_idle_stream','updated_unix':time.time()}))
                    break
                continue
            if line is None:break
            last_activity=time.monotonic()
            with (root/'kaggle-live.log').open('a',encoding='utf-8') as f:f.write(line)
            tail.append(line);tail=tail[-50:]
            (root/'kaggle-live-tail.txt').write_text(''.join(tail),encoding='utf-8')
            (root/'log_stream_status.json').write_text(json.dumps({'status':'streaming','updated_unix':time.time(),
                'traceback_in_tail':any('Traceback (most recent call last)' in s for s in tail)}))
        process.wait()
        reader.join(timeout=5)
        manager=root/'manager_status.json'
        if manager.exists() and json.loads(manager.read_text()).get('status')=='completed':break
        time.sleep(30)


if __name__=='__main__':main()
