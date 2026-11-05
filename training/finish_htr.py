"""Watch a launched training process and produce final reproducible evaluation artifacts."""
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
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    process = psutil.Process(args.pid)
    created = process.create_time()
    here = Path(__file__).parent
    status_path = args.run / "supervision.json"
    last_epoch = None
    def run_tool(name, options):
        return subprocess.run([sys.executable, str(here / name), *options], check=True)
    while process.is_running() and process.create_time() == created:
        history_path = args.run / "history.json"
        if history_path.exists():
            try:
                history = json.loads(history_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                time.sleep(2)
                continue
            key = (history[-1]["stage"], history[-1]["epoch"])
            if key != last_epoch:
                run_tool("report_htr.py", ["--run",str(args.run),"--svtr-baseline",str(args.baseline)])
                status_path.write_text(json.dumps({"status":"training","latest_epoch":key,
                    "latest_line_validation_cer":history[-1]["validation"]["cer"],
                    "pid":args.pid,"llm":False},indent=2),encoding="utf-8")
                last_epoch = key
        time.sleep(20)
    if not (args.run / "result.json").exists():
        status_path.write_text(json.dumps({"status":"training_failed_or_interrupted",
            "message":"No completed result.json; preserved completed-epoch checkpoints. No test evaluation performed.",
            "pid":args.pid},indent=2),encoding="utf-8")
        raise RuntimeError("Training ended without a completed result.json")
    # The training-selected checkpoint is locked before the one final test evaluation.
    output = args.run / "official_test_greedy.json"
    if not output.exists():
        run_tool("eval_htr.py", ["--run",str(args.run),"--manifest",str(args.data / "test.tsv"),"--output",str(output)])
    run_tool("report_htr.py", ["--run",str(args.run),"--svtr-baseline",str(args.baseline)])
    test = json.loads(output.read_text(encoding="utf-8"))
    result_path = args.run / "result.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    result.update(official_test_evaluated=True,official_test_metrics=test["metrics"])
    result_path.write_text(json.dumps(result,indent=2),encoding="utf-8")
    with (args.run / "REPORT.md").open("a",encoding="utf-8") as stream:
        stream.write("\nFinal locked-checkpoint official test (greedy, no LLM):\n\n")
        stream.write(json.dumps(test["metrics"],indent=2)+"\n")
    status_path.write_text(json.dumps({"status":"complete","official_test":test["metrics"],
        "checkpoint":str(args.run / "best.pdparams"),"llm":False},indent=2),encoding="utf-8")


if __name__ == "__main__":
    main()
