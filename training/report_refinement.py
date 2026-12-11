"""Summarize a padding-repair experiment from immutable saved predictions."""
import argparse
import json
from pathlib import Path

from analyze_htr_errors import summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    baseline = json.loads((args.run / "legacy_single_baseline.json").read_text(encoding="utf-8"))
    best = json.loads((args.run / "best_metrics.json").read_text(encoding="utf-8"))
    history_path = args.run / "history.json"
    history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
    finished = (args.run / "result.json").exists()
    path = args.run / f"epoch_{best['epoch']:02d}_val.json" if best["epoch"] else args.run / "masked_batch_baseline.json"
    candidate = json.loads(path.read_text(encoding="utf-8"))
    summary = {"status":"complete" if finished else "running", "best_epoch":best["epoch"],
        "baseline":summarize(baseline["predictions"]), "candidate":summarize(candidate["predictions"]),
        "llm":False,"test_used":False,"decoder":"greedy CTC"}
    (args.run / "comparison.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    lines=["# Padding-invariant OCR refinement", "", f"Status: {summary['status']}", "",
        "The comparison uses the same 574 validation images and standalone-compatible greedy CTC. No LLM or official test is used.", "",
        "| Checkpoint | CER | WER | Exact lines |", "| --- | ---: | ---: | ---: |"]
    bm=baseline["metrics"]
    lines.append(f"| Previous model, standalone baseline | {bm['cer']:.4%} | {bm['wer']:.4%} | {round(bm['exact_match']*bm['samples'])}/{bm['samples']} |")
    for record in history:
        m=record["validation"]
        lines.append(f"| Masked refinement epoch {record['epoch']} | {m['cer']:.4%} | {m['wer']:.4%} | {round(m['exact_match']*m['samples'])}/{m['samples']} |")
    lines += ["", f"Selected epoch: {best['epoch']} (epoch 0 means the unchanged baseline).", "",
        "## Digit-containing validation lines", "",
        "| Model | Lines | CER |", "| --- | ---: | ---: |"]
    for key in ("baseline","candidate"):
        s=summary[key]["strata"]["with_digits"]
        lines.append(f"| {key} | {s['samples']} | {s['cer']:.4%} |")
    lines += ["", "Paper benchmark numbers use a different experimental protocol and are not directly comparable.", ""]
    (args.run / "REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"status":summary["status"],"best_epoch":best["epoch"],
        "baseline_cer":bm["cer"],"candidate_cer":candidate["metrics"]["cer"]}))


if __name__ == "__main__":
    main()
