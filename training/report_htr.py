"""Render a reproducible progress/result report from saved OCR-only artifacts."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--svtr-baseline", type=Path, required=True)
    args = parser.parse_args()
    history = json.loads((args.run / "history.json").read_text(encoding="utf-8"))
    baseline = json.loads(args.svtr_baseline.read_text(encoding="utf-8"))["metrics"]
    best = min(history, key=lambda r: r["validation"]["cer"])
    finished = (args.run / "result.json").exists()
    final_test = args.run / "official_test_greedy.json"
    result = {"status": "complete" if finished else "running", "best_epoch": best,
              "baseline": baseline, "llm": False, "decoder": "greedy CTC",
              "beats_historical_svtr_development_cer": best["validation"]["cer"] < baseline["cer"],
              "baseline_limitation": "Historical SVTR may have seen development documents during pretraining.",
              "official_test_evaluated": final_test.exists()}
    (args.run / "comparison.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    lines = ["# OCR-only training results", "", f"Status: {result['status']}", "",
             "All model metrics below use greedy CTC, without beam language scores or LLM correction.", "",
             "| Stage | Epoch | Train loss | Train probe CER | Line validation CER | Line WER | Exact match |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in history:
        v = r["validation"]
        lines.append(f"| {r['stage']} | {r['epoch']} | {r['train_loss']:.4f} | {r['train_probe_cer']:.2%} | {v['cer']:.2%} | {v['wer']:.2%} | {v['exact_match']:.2%} |")
    lines += ["", f"Historical SVTR development baseline: CER {baseline['cer']:.2%}, WER {baseline['wer']:.2%}.",
              "The baseline is not unseen relative to its original initialization. The fresh model starts from random weights.",
              "The official test is evaluated once after training selects the checkpoint; see official_test_greedy.json when available.", ""]
    (args.run / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"status": result["status"], "best_cer": best["validation"]["cer"],
                      "baseline_cer": baseline["cer"], "beats_baseline": result["beats_historical_svtr_development_cer"]}))


if __name__ == "__main__":
    main()
