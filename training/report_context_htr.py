"""Progress and error strata for the residual/attention architecture experiment."""
import argparse
import json
from pathlib import Path

from analyze_htr_errors import summarize


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,required=True)
    args=parser.parse_args()
    base_path=args.run/"architecture_init_val.json"
    if not base_path.exists():
        print(json.dumps({"status":"initial_validation_pending"}))
        return
    baseline=json.loads(base_path.read_text(encoding="utf-8"))
    best_path=args.run/"best_metrics.json"
    best=json.loads(best_path.read_text(encoding="utf-8")) if best_path.exists() else {"epoch":0,"validation":baseline["metrics"]}
    history_path=args.run/"history.json"
    history=json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
    final_path=args.run/"result.json"
    finished=final_path.exists()
    candidate_path=args.run/f"epoch_{best['epoch']:02d}_val.json" if best["epoch"] else base_path
    if finished:
        candidate_path=args.run/"best_single_val.json"
    candidate=json.loads(candidate_path.read_text(encoding="utf-8"))
    result={"status":"completed" if finished else "training","best_epoch":best["epoch"],
        "completed_epochs":len(history),"baseline":summarize(baseline["predictions"]),
        "candidate":summarize(candidate["predictions"]),"llm":False,"test_evaluated":False}
    (args.run/"comparison.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    provenance=json.loads((args.run/"provenance.json").read_text(encoding="utf-8"))
    is_aug=provenance.get("training_arguments",{}).get("variant")=="augmentation"
    title="Training-only affine augmentation OCR experiment" if is_aug else "Residual CNN + visual attention OCR experiment"
    epoch_label="Augmentation" if is_aug else "Context"
    lines=["# "+title, "",
        f"Status: {result['status']}; completed epochs: {len(history)}; selected epoch: {best['epoch']}.","",
        "All results use the same locked 574-line development set and greedy CTC. No LLM, external text corpus or official test is used.","",
        "| Model | CER | WER | Exact lines |","| --- | ---: | ---: | ---: |"]
    bm=baseline["metrics"]
    lines.append(f"| Prior masked HTR baseline | {bm['cer']:.4%} | {bm['wer']:.4%} | {round(bm['exact_match']*bm['samples'])}/{bm['samples']} |")
    for record in history:
        v=record["validation"]
        lines.append(f"| {epoch_label} epoch {record['epoch']} | {v['cer']:.4%} | {v['wer']:.4%} | {round(v['exact_match']*v['samples'])}/{v['samples']} |")
    lines.extend(["","The selected checkpoint is retained by lowest CER, not by the lowest training loss.","",
        "## Validation lines containing digits", "", "| Model | Lines | CER |", "| --- | ---: | ---: |"])
    for key in ("baseline","candidate"):
        v=result[key]["strata"]["with_digits"]
        lines.append(f"| {key} | {v['samples']} | {v['cer']:.4%} |")
    lines.extend(["", "This is a repeated-development-set comparison. It is not an independent test/generalization claim.",""])
    (args.run/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print(json.dumps({"status":result["status"],"completed_epochs":len(history),"best_epoch":best["epoch"],
        "baseline_cer":bm["cer"],"candidate_cer":candidate["metrics"]["cer"]}))


if __name__=="__main__":
    main()
