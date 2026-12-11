"""Update local scratch-run reports and check the final validation comparison."""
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
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    process = psutil.Process(args.pid)
    created = process.create_time()
    here = Path(__file__).parent
    previous = None
    while True:
        state_path = args.run / "status.json"
        try:
            state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
        except json.JSONDecodeError:
            time.sleep(2)
            continue
        history_path = args.run / "history.json"
        signature = (history_path.stat().st_mtime if history_path.exists() else 0,
                     state.get("status") in {"completed", "failed", "interrupted"})
        if (args.run / "provenance.json").exists() and signature != previous:
            subprocess.run([sys.executable, str(here / "report_scratch_training.py"),
                "--run", str(args.run), "--baseline", str(args.baseline)], check=True)
            previous = signature
        if (args.run / "result.json").exists():
            subprocess.run([sys.executable, str(here / "analyze_htr_errors.py"),
                "--baseline", str(args.baseline), "--candidate", str(args.run / "best_single_val.json"),
                "--output", str(args.run / "paired_comparison.json")], check=True)
            break
        try:
            running = process.is_running() and process.create_time() == created
        except psutil.NoSuchProcess:
            running = False
        if not running:
            (args.run / "supervision.json").write_text(json.dumps({"status": "failed_or_interrupted",
                "message": "No result.json. Complete-epoch training state is preserved for explicit resume.",
                "pid": args.pid}, indent=2), encoding="utf-8")
            break
        time.sleep(20)


if __name__ == "__main__":
    main()
