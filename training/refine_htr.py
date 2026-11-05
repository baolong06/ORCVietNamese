"""Controlled visual-only repair of padding-dependent normalization.

Warm starts from the previous fresh-trained HTR checkpoint, not historical SVTR.
Uses only training lines, selects by full validation CER, never loads official test.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import time

from train_htr import HTR, Images, batches, cool, evaluate, nn, np, paddle
from train_htr import manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=0.00005)
    parser.add_argument("--max-temperature", type=int, default=82)
    parser.add_argument("--seed", type=int, default=20261105)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new output directory; source artifacts are immutable.")
    args.output.mkdir(parents=True)
    if not paddle.is_compiled_with_cuda():
        raise RuntimeError("CUDA required; no CPU fallback")
    paddle.set_device("gpu:0")
    random.seed(args.seed)
    np.random.seed(args.seed)
    paddle.seed(args.seed)
    source = json.loads((args.source_run / "provenance.json").read_text(encoding="utf-8"))
    characters = source["alphabet"]
    encoding = {c:i+1 for i,c in enumerate(characters)}
    height, width = source["arguments"]["height"], source["arguments"]["line_width"]
    training_rows = manifest(args.data / "train.tsv")
    validation_rows = manifest(args.data / "val.tsv")
    train = Images(training_rows, encoding, width, height)
    val = Images(validation_rows, encoding, width, height)
    checkpoint = args.source_run / "best.pdparams"
    state = paddle.load(str(checkpoint))
    for name, mode, size in [("legacy_single_baseline", "legacy", 1),
                             ("masked_batch_baseline", "masked", 8),
                             ("masked_single_baseline", "masked", 1)]:
        model = HTR(len(characters)+1, mode)
        model.set_state_dict(state)
        metrics = evaluate(model, val, characters, size, args.output / f"{name}.json")
        print(name + " " + json.dumps(metrics), flush=True)
        del model
    original = json.loads((args.output / "legacy_single_baseline.json").read_text(encoding="utf-8"))["metrics"]
    masked_batch = json.loads((args.output / "masked_batch_baseline.json").read_text(encoding="utf-8"))
    masked_single = json.loads((args.output / "masked_single_baseline.json").read_text(encoding="utf-8"))
    by_path = {r["image"]:r["prediction"] for r in masked_single["predictions"]}
    changed = sum(by_path[r["image"]] != r["prediction"] for r in masked_batch["predictions"])
    if changed:
        raise RuntimeError(f"Masked batch/single mismatch on {changed} lines")
    provenance = dict(source)
    provenance.update(
        padding_mode="masked",
        initialization="previous fresh HTR training best checkpoint; no historical UIT model or LLM",
        source_checkpoint=str(checkpoint), source_checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        source_code_sha256=hashlib.sha256(Path(__file__).with_name("train_htr.py").read_bytes()).hexdigest(),
        refinement_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        refinement_arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
        batch_geometry="sort by image width only, independent of labels",
        historical_test_already_used_for_prior_run_reporting=True,
        test_policy="not loaded or used for this refinement; validation-only development comparison",
        batch_single_prediction_mismatches=changed)
    (args.output / "provenance.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf-8")
    for name in ("train_htr.py", "refine_htr.py"):
        (args.output / name).write_bytes(Path(__file__).with_name(name).read_bytes())
    model = HTR(len(characters)+1, "masked")
    model.set_state_dict(state)
    optimizer = paddle.optimizer.AdamW(parameters=model.parameters(),learning_rate=args.lr,
        weight_decay=0.0001,grad_clip=nn.ClipGradByGlobalNorm(5.))
    loss_fn = nn.CTCLoss(blank=0, reduction="none")
    scaler = paddle.amp.GradScaler(init_loss_scaling=128.)
    best = masked_batch["metrics"]["cer"]
    paddle.save(model.state_dict(),str(args.output / "best.pdparams"))
    best_record = {"stage":"masked_baseline","epoch":0,"validation":masked_batch["metrics"]}
    (args.output / "best_metrics.json").write_text(json.dumps(best_record,indent=2),encoding="utf-8")
    history = []
    for epoch in range(1,args.epochs+1):
        model.train()
        lr = args.lr*(.2+.8*(1+math.cos(math.pi*(epoch-1)/args.epochs))/2)
        optimizer.set_lr(lr)
        schedule = batches(train,args.batch_size,True)
        total_loss, seen = 0.,0
        start = time.perf_counter()
        for step,indices in enumerate(schedule,1):
            if step % 5 == 1:
                cool(args.max_temperature)
            image,labels,lengths,label_lengths = train.batch(indices,True)
            with paddle.amp.auto_cast(level="O1"):
                logits = model(image,lengths)
            loss=(loss_fn(logits.astype("float32").transpose([1,0,2]),labels,lengths.cpu(),label_lengths)
                  / label_lengths.astype("float32")).mean()
            if not bool(paddle.isfinite(loss).item()):
                raise FloatingPointError("Nonfinite CTC loss")
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
            optimizer.clear_grad()
            total_loss+=float(loss.item())*len(indices)
            seen+=len(indices)
            if step%80==0 or step==len(schedule):
                print(json.dumps({"epoch":epoch,"step":step,"steps":len(schedule),"loss":total_loss/seen,
                    "seconds":round(time.perf_counter()-start,1)}),flush=True)
        metrics=evaluate(model,val,characters,8,args.output/f"epoch_{epoch:02d}_val.json")
        record={"stage":"masked_refinement","epoch":epoch,"train_loss":total_loss/seen,
                "lr":lr,"validation":metrics,"elapsed_seconds":time.perf_counter()-start}
        history.append(record)
        paddle.save(model.state_dict(),str(args.output/"latest.pdparams"))
        paddle.save(optimizer.state_dict(),str(args.output/"latest.pdopt"))
        if metrics["cer"]<best:
            best=metrics["cer"]
            best_record=record
            paddle.save(model.state_dict(),str(args.output/"best.pdparams"))
            (args.output/"best_metrics.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
        (args.output/"history.json").write_text(json.dumps(history,indent=2),encoding="utf-8")
        print("EPOCH "+json.dumps(record),flush=True)
    model.set_state_dict(paddle.load(str(args.output/"best.pdparams")))
    single=evaluate(model,val,characters,1,args.output/"best_single_val.json")
    batch=evaluate(model,val,characters,8,args.output/"best_batch_val.json")
    result={"status":"completed","baseline_single":original,"best_single_validation":single,
        "best_batch_validation":batch,"best_epoch":best_record["epoch"],
        "cer_improvement_absolute":original["cer"]-single["cer"],
        "llm":False,"decoder":"greedy CTC","official_test_evaluated":False}
    (args.output/"result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("RESULT "+json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
