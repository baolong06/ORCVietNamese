"""Run the independent augmentation trial after the active architecture trial.

Bounded local execution only: no messages, test evaluation or web replacement.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

import psutil


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context-pid",type=int,required=True)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--source-run",type=Path,required=True)
    parser.add_argument("--data",type=Path,required=True)
    args=parser.parse_args()
    here=Path(__file__).parent
    context=args.root/"context-v1"
    output=args.root/"augmentation-v1"
    status=args.root/"experiments_status.json"
    def state(stage,**extra):
        status.write_text(json.dumps({"stage":stage,"llm":False,"test_used":False,**extra},indent=2),encoding="utf-8")
    state("waiting_for_context",context_pid=args.context_pid)
    try:
        process=psutil.Process(args.context_pid)
        created=process.create_time()
        while process.is_running() and process.create_time()==created:
            time.sleep(20)
    except psutil.NoSuchProcess:
        pass
    if not (context/"result.json").exists():
        state("context_failed_or_interrupted",augmentation_started=False)
        return
    if output.exists():
        raise ValueError("Augmentation output already exists; refusing a duplicate trainer")
    command=[sys.executable,str(here/"train_context_htr.py"),"--source-run",str(args.source_run),
        "--data",str(args.data),"--output",str(output),"--variant","augmentation",
        "--epochs","8","--patience","4","--base-lr-scale","1","--lr","0.00003",
        "--max-temperature","80","--step-delay","0.1"]
    with (args.root/"augmentation.stdout.log").open("w",encoding="utf-8") as stdout, \
         (args.root/"augmentation.stderr.log").open("w",encoding="utf-8") as stderr:
        child=subprocess.Popen(command,stdout=stdout,stderr=stderr)
        state("augmentation_training",pid=child.pid)
        previous=-1
        while child.poll() is None:
            p=output/"history.json"
            try:
                n=len(json.loads(p.read_text(encoding="utf-8"))) if p.exists() else 0
            except json.JSONDecodeError:
                time.sleep(2)
                continue
            if n!=previous and (output/"architecture_init_val.json").exists():
                subprocess.run([sys.executable,str(here/"report_context_htr.py"),"--run",str(output)],check=True)
                previous=n
            time.sleep(20)
    if child.returncode!=0 or not (output/"result.json").exists():
        state("augmentation_failed",exit_code=child.returncode)
        return
    subprocess.run([sys.executable,str(here/"report_context_htr.py"),"--run",str(output)],check=True)
    subprocess.run([sys.executable,str(here/"analyze_htr_errors.py"),
        "--baseline",str(output/"architecture_init_val.json"),"--candidate",str(output/"best_single_val.json"),
        "--output",str(output/"paired_comparison.json")],check=True)
    comparisons={}
    for name in ("context-v1","augmentation-v1"):
        run=args.root/name
        result=json.loads((run/"result.json").read_text(encoding="utf-8"))
        comparisons[name]={"best_epoch":result["best_epoch"],"metrics":result["best_single_validation"],
                           "beats_source_cer":result["beats_source_cer"],"path":str(run)}
    state("completed",experiments=comparisons)
    (args.root/"experiments_summary.json").write_text(json.dumps(comparisons,indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
