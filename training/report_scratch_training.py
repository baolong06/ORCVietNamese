"""Summarize an end-to-end random-initialization run from saved predictions."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    args = parser.parse_args()
    provenance_path = args.run / "provenance.json"
    if not provenance_path.exists():
        return
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    status = json.loads((args.run / "status.json").read_text(encoding="utf-8"))
    history_path = args.run / "history.json"
    history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
    best_path = args.run / "best_metrics.json"
    best = json.loads(best_path.read_text(encoding="utf-8")) if best_path.exists() else None
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))["metrics"]
    summary = {"status": status["status"], "initialization": provenance["initialization"],
        "source_checkpoint": provenance["source_checkpoint"], "completed_epochs": len(history),
        "best": best, "previous_best_development_baseline": baseline,
        "llm": False, "official_test_evaluated": False}
    (args.run / "comparison.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    lines = ["# Improved OCR architecture: full training from random initialization", "",
        f"Status: {status['status']}. Completed epochs: {len(history)}.", "",
        f"GPU: {provenance['gpu']}. Parameters: {provenance['parameters']:,}; all trainable.", "",
        "No source model checkpoint, LLM, external text model or test-set optimization is used.", "",
        "## Schedule", "",
        f"Word epochs: {provenance['arguments']['word_epochs']}; line epochs up to {provenance['arguments']['line_epochs']}.",
        "Word training is supervised character pretraining within this same freshly initialized network.", "",
        "## Completed-epoch results", "",
        "| Stage | Epoch | Train loss | Word probe CER | Train line probe CER | Line validation CER | Line WER | Exact lines |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for record in history:
        v = record["validation"]
        lines.append(f"| {record['stage']} | {record['epoch']} | {record['train_loss']:.4f} | "
            f"{record['word_validation']['cer']:.2%} | {record['train_probe_cer']:.2%} | {v['cer']:.2%} | "
            f"{v['wer']:.2%} | {round(v['samples']*v['exact_match'])}/{v['samples']} |")
    lines.extend(["", f"Previous best (augmentation-v1) on the same locked development images: CER {baseline['cer']:.4%}, "
                  f"WER {baseline['wer']:.4%}, exact {round(baseline['samples']*baseline['exact_match'])}/{baseline['samples']}.",
                  "This development set has been used repeatedly; improvements are not independent held-out evidence.", "",
                  "Check status.json and train.stdout.log for the active batch and thermal pauses. "
                  "The presence of result.json confirms normal completion.", ""])
    (args.run / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"status": summary["status"], "completed_epochs": len(history),
        "best_validation_cer": best["validation"]["cer"] if best else None}), flush=True)


if __name__ == "__main__":
    main()
