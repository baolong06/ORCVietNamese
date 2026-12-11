"""Train visual residual/attention capacity from a masked HTR checkpoint on GPU."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import time

from context_htr import ContextHTR
from htr_augmentation import AffineImages
from train_htr import HTR, Images, batches, cool, evaluate, manifest, nn, np, paddle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, required=True)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--accumulate", type=int, default=2)
    parser.add_argument("--lr", type=float, default=0.0001)
    parser.add_argument("--base-lr-scale", type=float, default=0.1)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--max-temperature", type=int, default=80)
    parser.add_argument("--step-delay", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=20261105)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--variant", choices=["context", "augmentation"], default="context")
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new directory; never overwrite a completed experiment.")
    if not paddle.is_compiled_with_cuda():
        raise RuntimeError("GPU CUDA build required")
    paddle.set_device("gpu:0")
    args.output.mkdir(parents=True)
    random.seed(args.seed)
    np.random.seed(args.seed)
    paddle.seed(args.seed)
    source = json.loads((args.source_run / "provenance.json").read_text(encoding="utf-8"))
    if source.get("padding_mode") != "masked":
        raise ValueError("Source checkpoint must have validated masked normalization")
    characters = source["alphabet"]
    alphabet = json.loads((args.data / "alphabet.json").read_text(encoding="utf-8"))
    if alphabet != characters:
        raise ValueError("Training alphabet differs from the source checkpoint")
    for name in ("train.tsv", "val.tsv", "alphabet.json"):
        expected = source["data_summary"].get(name + "_sha256")
        actual = hashlib.sha256((args.data / name).read_bytes()).hexdigest()
        if expected and expected != actual:
            raise ValueError(f"Data drift in {name}")
    encoding = {c:i+1 for i,c in enumerate(characters)}
    height = source["arguments"]["height"]
    width = source["arguments"]["line_width"]
    train_rows = manifest(args.data / "train.tsv")
    val_rows = manifest(args.data / "val.tsv")
    if args.smoke:
        train_rows, val_rows = train_rows[:16], val_rows[:16]
        args.epochs = 1
    train_class = AffineImages if args.variant == "augmentation" else Images
    train = train_class(train_rows, encoding, width, height)
    val = Images(val_rows, encoding, width, height)
    model = ContextHTR(len(characters)+1) if args.variant == "context" else HTR(len(characters)+1,"masked")
    source_state = paddle.load(str(args.source_run / "best.pdparams"))
    if args.variant == "context":
        model.load_base(source_state)
    else:
        model.set_state_dict(source_state)
    provenance = dict(source)
    provenance.update(model_type="context_htr_v1" if args.variant=="context" else "htr", padding_mode="masked",
        architecture=("9 CNN convolutions (2 residual blocks), 2 BiLSTM layers, 2 visual self-attention blocks, CTC"
                      if args.variant=="context" else "masked CNN-BiLSTM-CTC baseline, training-only affine augmentation"),
        parameters=sum(int(np.prod(p.shape)) for p in model.parameters()),
        source_checkpoint=str(args.source_run / "best.pdparams"),
        source_checkpoint_sha256=hashlib.sha256((args.source_run / "best.pdparams").read_bytes()).hexdigest(),
        training_arguments={k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
        initialization="base from fresh-trained masked HTR; new residual projections zero-initialized when present",
        augmentation=("same mild brightness/contrast as baseline; no geometric changes" if args.variant=="context"
                      else "mild affine: rotation +/-0.9 degrees, shear +/-0.04, x-scale 0.9-1.1, expanded canvas, probability 0.7; plus same photometric variation"),
        llm=False, language_model=False, official_test_used=False,
        reference_independent_input=True)
    provenance["source_hashes"] = {}
    for name in ("train_htr.py", "context_htr.py", "htr_augmentation.py", "train_context_htr.py"):
        data = Path(__file__).with_name(name).read_bytes()
        (args.output / name).write_bytes(data)
        provenance["source_hashes"][name] = hashlib.sha256(data).hexdigest()
    (args.output / "provenance.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf-8")
    print("PROVENANCE " + json.dumps({k:provenance[k] for k in ["model_type","architecture","parameters","llm","source_checkpoint_sha256"]}),flush=True)
    baseline = evaluate(model,val,characters,4,args.output/"architecture_init_val.json")
    if not args.smoke:
        source_pred = json.loads((args.source_run / "best_single_val.json").read_text(encoding="utf-8"))["predictions"]
        original = {row["image"]:row["prediction"] for row in source_pred}
        init_pred = json.loads((args.output/"architecture_init_val.json").read_text(encoding="utf-8"))["predictions"]
        mismatches = sum(original.get(row["image"]) != row["prediction"] for row in init_pred)
        if mismatches:
            raise RuntimeError(f"Identity transfer changed {mismatches} baseline predictions")
    print("BASELINE " + json.dumps(baseline),flush=True)
    base_params, new_params = [], []
    for name,param in model.named_parameters():
        (new_params if name.startswith(("visual_residual.","attention.")) else base_params).append(param)
    groups = [{"params":base_params,"learning_rate":args.base_lr_scale}]
    if new_params:
        groups.append({"params":new_params})
    optimizer = paddle.optimizer.AdamW(learning_rate=args.lr, parameters=groups,
        weight_decay=0.0001,grad_clip=nn.ClipGradByGlobalNorm(5.))
    ctc = nn.CTCLoss(blank=0,reduction="none")
    scaler = paddle.amp.GradScaler(init_loss_scaling=128.)
    best, stale = baseline["cer"],0
    history=[]
    best_record={"epoch":0,"validation":baseline,"stage":"identity_initialization"}
    paddle.save(model.state_dict(),str(args.output/"best.pdparams"))
    (args.output/"best_metrics.json").write_text(json.dumps(best_record,indent=2),encoding="utf-8")
    for epoch in range(1,args.epochs+1):
        model.train()
        lr=args.lr*(.2+.8*(1+math.cos(math.pi*(epoch-1)/args.epochs))/2)
        optimizer.set_lr(lr)
        schedule=batches(train,args.batch_size,True)
        optimizer.clear_grad()
        loss_sum, seen=0.,0
        started=time.perf_counter()
        group_weight=1
        for step,indices in enumerate(schedule,1):
            if (step-1)%args.accumulate==0:
                cool(args.max_temperature)
                group_weight=sum(len(item) for item in schedule[step-1:step-1+args.accumulate])
            image,labels,lengths,label_lengths=train.batch(indices,True)
            with paddle.amp.auto_cast(level="O1"):
                logits=model(image,lengths)
            loss=(ctc(logits.astype("float32").transpose([1,0,2]),labels,lengths.cpu(),label_lengths)
                  /label_lengths.astype("float32")).mean()
            if not bool(paddle.isfinite(loss).item()):
                raise FloatingPointError("Nonfinite training loss")
            scaler.scale(loss*len(indices)/group_weight).backward()
            if step%args.accumulate==0 or step==len(schedule):
                scaler.step(optimizer)
                scaler.update()
                optimizer.clear_grad()
            loss_sum+=float(loss.item())*len(indices)
            seen+=len(indices)
            if args.step_delay:
                time.sleep(args.step_delay)
            if step%100==0 or step==len(schedule):
                print(json.dumps({"epoch":epoch,"step":step,"steps":len(schedule),"loss":loss_sum/seen,
                    "seconds":round(time.perf_counter()-started,1)}),flush=True)
        metrics=evaluate(model,val,characters,4,args.output/f"epoch_{epoch:02d}_val.json")
        record={"stage":"context_architecture" if args.variant=="context" else "affine_augmentation",
            "epoch":epoch,"train_loss":loss_sum/seen,
            "lr_new":lr,"lr_base":lr*args.base_lr_scale,"validation":metrics,
            "elapsed_seconds":time.perf_counter()-started}
        history.append(record)
        paddle.save(model.state_dict(),str(args.output/"latest.pdparams"))
        paddle.save(optimizer.state_dict(),str(args.output/"latest.pdopt"))
        if metrics["cer"]<best:
            best,stale=metrics["cer"],0
            best_record=record
            paddle.save(model.state_dict(),str(args.output/"best.pdparams"))
            (args.output/"best_metrics.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
        else:
            stale+=1
        (args.output/"history.json").write_text(json.dumps(history,indent=2),encoding="utf-8")
        print("EPOCH "+json.dumps(record),flush=True)
        if stale>=args.patience:
            break
    model.set_state_dict(paddle.load(str(args.output/"best.pdparams")))
    single=evaluate(model,val,characters,1,args.output/"best_single_val.json")
    batch=evaluate(model,val,characters,4,args.output/"best_batch_val.json")
    first=json.loads((args.output/"best_single_val.json").read_text(encoding="utf-8"))["predictions"]
    by_path={row["image"]:row["prediction"] for row in first}
    second=json.loads((args.output/"best_batch_val.json").read_text(encoding="utf-8"))["predictions"]
    mismatches=sum(by_path[row["image"]]!=row["prediction"] for row in second)
    if mismatches:
        raise RuntimeError(f"Batch/single predictions differ on {mismatches} images")
    result={"status":"completed","baseline":baseline,"best_single_validation":single,
        "best_batch_validation":batch,"best_epoch":best_record["epoch"],"epochs_completed":len(history),
        "batch_single_mismatches":mismatches,"llm":False,"decoder":"greedy CTC",
        "official_test_evaluated":False,"beats_source_cer":single["cer"]<baseline["cer"]}
    (args.output/"result.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("RESULT "+json.dumps(result),flush=True)


if __name__ == "__main__":
    main()
