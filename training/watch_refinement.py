"""Refresh local refinement reports and record completion/failure without messaging."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

import psutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--kind", choices=["masked", "context"], default="masked")
    args = parser.parse_args()
    process = psutil.Process(args.pid)
    created = process.create_time()
    last = None
    here = Path(__file__).parent
    state = args.run / "supervision.json"
    report = "report_context_htr.py" if args.kind == "context" else "report_refinement.py"
    baseline = "architecture_init_val.json" if args.kind == "context" else "legacy_single_baseline.json"
    while True:
        history_path = args.run / "history.json"
        try:
            history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
        except json.JSONDecodeError:
            time.sleep(2)
            continue
        finished = (args.run / "result.json").exists()
        key = (len(history), finished)
        if key != last:
            subprocess.run([sys.executable,str(here/report),"--run",str(args.run)],check=True)
            record = {"status":"completed" if finished else "training", "completed_epochs":len(history),
                      "pid":args.pid,"llm":False,"test_evaluated":False}
            if history:
                record["latest_validation"] = history[-1]["validation"]
            state.write_text(json.dumps(record,indent=2),encoding="utf-8")
            last = key
        if finished:
            subprocess.run([sys.executable,str(here/"analyze_htr_errors.py"),
                "--baseline",str(args.run/baseline),
                "--candidate",str(args.run/"best_single_val.json"),
                "--output",str(args.run/"paired_comparison.json")],check=True)
            break
        try:
            running = process.is_running() and process.create_time() == created
        except psutil.NoSuchProcess:
            running = False
        if not running:
            state.write_text(json.dumps({"status":"failed_or_interrupted","completed_epochs":len(history),
                "message":"No completed result.json; saved checkpoints remain available.","pid":args.pid},indent=2),encoding="utf-8")
            break
        time.sleep(20)


if __name__ == "__main__":
    main()
