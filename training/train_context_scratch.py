"""Train all residual CNN/BiLSTM/visual-attention weights from random initialization.

Only image/transcript pairs enter learning. Checkpoint selection uses greedy
CTC on development lines; official test and the web/LLM backend are never read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import time

from context_htr import model_from_provenance
from baseline_models import BASELINES
from htr_augmentation import AffineImages
from train_htr import Images, batches, cool, evaluate, manifest, nn, np, paddle
from training_io import atomic_json, replace_file


def save_training_state(path, model, optimizer, scaler, progress):
    pending = path.with_name(path.name + ".pending")
    paddle.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(),
                 "optimizer_slot_names": optimizer_slot_names(model, optimizer),
                 "scaler": scaler.state_dict(), "progress": progress}, str(pending))
    replace_file(pending, path)


def optimizer_slot_names(model, optimizer):
    # Paddle's generated accumulator names change with layer/optimizer creation
    # order. Bind them to logical model keys, not process-specific tensor names.
    names = {param.name: name for name, param in model.named_parameters()}
    return {kind: {names[param_name]: value.name for param_name, value in slots.items()}
            for kind, slots in optimizer._accumulators.items()}


def restore_optimizer(model, optimizer, checkpoint):
    if checkpoint["optimizer"].get("master_weights"):
        raise ValueError("This runner uses O1 with float32 parameters; unexpected master weights")
    optimizer._create_accumulators(paddle.static.default_main_program().global_block(), list(model.parameters()))
    current = optimizer_slot_names(model, optimizer)
    previous = checkpoint["optimizer_slot_names"]
    if current.keys() != previous.keys():
        raise ValueError("Optimizer accumulator types differ")
    values = {}
    for kind, slots in current.items():
        if slots.keys() != previous[kind].keys():
            raise ValueError("Optimizer parameter mapping differs")
        for name, tensor_name in slots.items():
            values[tensor_name] = checkpoint["optimizer"][previous[kind][name]]
    optimizer.set_state_dict(values)


def epoch_lr(peak, epoch, epochs, warmup):
    if epoch <= warmup:
        return peak * epoch / warmup
    fraction = (epoch - warmup - 1) / max(1, epochs - warmup - 1)
    return peak * (0.1 + 0.9 * (1 + math.cos(math.pi * fraction)) / 2)


def seed_epoch(seed, stage, epoch):
    value = seed + (10000 if stage == "line" else 0) + epoch
    random.seed(value)
    np.random.seed(value)
    paddle.seed(value)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-type", choices=["context_htr_v1", *BASELINES], default="context_htr_v1")
    parser.add_argument("--word-epochs", type=int, default=5)
    parser.add_argument("--line-epochs", type=int, default=60)
    parser.add_argument("--min-line-epochs", type=int, default=20)
    parser.add_argument("--patience", type=int, default=12)
    parser.add_argument("--word-batch", type=int, default=16)
    parser.add_argument("--word-accumulate", type=int, default=3)
    parser.add_argument("--line-batch", type=int, default=4)
    parser.add_argument("--line-accumulate", type=int, default=2)
    parser.add_argument("--word-lr", type=float, default=0.0003)
    parser.add_argument("--line-lr", type=float, default=0.0002)
    parser.add_argument("--height", type=int, default=80)
    parser.add_argument("--word-width", type=int, default=384)
    parser.add_argument("--line-width", type=int, default=1536)
    parser.add_argument("--max-temperature", type=int, default=80)
    parser.add_argument("--step-delay", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=20261105)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not paddle.is_compiled_with_cuda():
        raise RuntimeError("CUDA GPU required; CPU training is not permitted for this run")
    paddle.set_device("gpu:0")
    if args.height != 80:
        raise ValueError("This model configuration requires height 80")
    numeric = [args.word_epochs, args.line_epochs, args.word_batch, args.line_batch,
               args.word_accumulate, args.line_accumulate, args.patience]
    if any(value < 1 for value in numeric):
        raise ValueError("Epochs, batches, accumulation and patience must be positive")
    if args.output.exists() and not args.resume:
        raise ValueError("Output exists; choose a new run or explicitly --resume")
    if args.resume and not (args.output / "latest_state.pdparams").exists():
        raise ValueError("No complete training state available to resume")
    if args.resume and (args.output / "result.json").exists():
        raise ValueError("Run already completed; use a separate experiment for further training")
    args.output.mkdir(parents=True, exist_ok=args.resume)
    status_path = args.output / "status.json"
    if args.resume and status_path.exists():
        import psutil
        previous_status = json.loads(status_path.read_text(encoding="utf-8"))
        try:
            previous_process = psutil.Process(previous_status["pid"])
            if previous_status.get("process_created") == previous_process.create_time():
                raise ValueError("The prior trainer is still running; refusing a duplicate")
        except (psutil.NoSuchProcess, KeyError):
            pass
    import psutil
    identity = {"pid": os.getpid(), "process_created": psutil.Process().create_time()}
    def status(state, **fields):
        atomic_json(status_path, {"status": state, **identity, "llm": False,
                    "initialization": "random", "updated_unix": time.time(), **fields})
    status("preparing")
    try:
        random.seed(args.seed)
        np.random.seed(args.seed)
        paddle.seed(args.seed)
        characters = json.loads((args.data / "alphabet.json").read_text(encoding="utf-8"))
        data_summary = json.loads((args.data / "htr_summary.json").read_text(encoding="utf-8"))
        manifest_names = ["train.tsv", "val.tsv", "word_train.tsv", "word_val.tsv", "alphabet.json"]
        hashes = {name: sha256(args.data / name) for name in manifest_names}
        for name, digest in hashes.items():
            expected = data_summary.get(name + "_sha256")
            if expected and digest != expected:
                raise ValueError(f"Manifest drift: {name}")
        encoding = {char: i + 1 for i, char in enumerate(characters)}
        line_train = manifest(args.data / "train.tsv")
        line_val = manifest(args.data / "val.tsv")
        word_train = manifest(args.data / "word_train.tsv")
        word_val = manifest(args.data / "word_val.tsv")
        for rows in (line_train, line_val, word_train, word_val):
            for path, text in rows:
                if set(text) - set(encoding):
                    raise ValueError(f"OOV target: {path}")
                if not Path(path).is_file():
                    raise FileNotFoundError(path)
        if args.smoke:
            line_train, line_val = line_train[:16], line_val[:16]
            word_train, word_val = word_train[:48], word_val[:32]
            args.word_epochs = args.line_epochs = 1
        validation_words = random.Random(20261105).sample(word_val, min(1024, len(word_val)))
        val_lines = Images(line_val, encoding, args.line_width, args.height)
        val_words = Images(validation_words, encoding, args.word_width, args.height)
        probe_rows = random.Random(20261105).sample(line_train, min(64, len(line_train)))
        train_probe = Images(probe_rows, encoding, args.line_width, args.height)
        model = model_from_provenance({"model_type": args.model_type, "alphabet": characters, "padding_mode": "masked"})
        for parameter in model.parameters():
            if parameter.stop_gradient:
                raise RuntimeError("Unexpected frozen parameter")
        config = {k: str(v.resolve()) if isinstance(v, Path) else v for k, v in vars(args).items()
                  if k != "resume"}
        provenance = {
            "model_type": args.model_type, "padding_mode": "masked", "alphabet": characters,
            "arguments": config, "manifest_sha256": hashes, "data_summary": data_summary,
            "initialization": "random; no checkpoint loaded", "source_checkpoint": None,
            "parameters": sum(int(np.prod(p.shape)) for p in model.parameters()),
            "trainable_parameters": sum(int(np.prod(p.shape)) for p in model.parameters() if not p.stop_gradient),
            "architecture": (BASELINES[args.model_type]["architecture"] if args.model_type in BASELINES else
                "9 convolution layers including 2 residual blocks + 2 BiLSTM layers + 2 visual self-attention blocks + CTC"),
            "paddle": paddle.__version__, "device": paddle.device.get_device(),
            "gpu": paddle.device.cuda.get_device_name(), "llm": False, "language_model": False,
            "decoder": "greedy CTC", "official_test_read": False,
            "augmentation": "training-only mild affine with expanded white canvas plus brightness/contrast",
            "resume_semantics": "complete epoch; per-epoch deterministic seeds; model/optimizer/AMP state restored",
            "counts": {"train_lines": len(line_train), "val_lines": len(line_val),
                       "train_words": len(word_train), "word_val_probe": len(validation_words)},
        }
        provenance["source_hashes"] = {}
        for name in ("train_htr.py", "context_htr.py", "baseline_models.py", "htr_augmentation.py", "train_context_scratch.py", "training_io.py"):
            content = Path(__file__).with_name(name).read_bytes()
            provenance["source_hashes"][name] = hashlib.sha256(content).hexdigest()
        if args.resume:
            previous = json.loads((args.output / "provenance.json").read_text(encoding="utf-8"))
            for key in ("model_type", "alphabet", "arguments", "manifest_sha256", "source_hashes"):
                if previous[key] != provenance[key]:
                    raise ValueError(f"Resume differs from original {key}")
        else:
            atomic_json(args.output / "provenance.json", provenance)
            for name in provenance["source_hashes"]:
                (args.output / name).write_bytes(Path(__file__).with_name(name).read_bytes())
        print("PROVENANCE " + json.dumps({key: provenance[key] for key in
            ["initialization", "source_checkpoint", "parameters", "trainable_parameters", "gpu", "counts", "llm"]}), flush=True)
        optimizer = paddle.optimizer.AdamW(learning_rate=args.word_lr, parameters=model.parameters(),
            weight_decay=0.0001, grad_clip=nn.ClipGradByGlobalNorm(5.))
        scaler = paddle.amp.GradScaler(init_loss_scaling=128.)
        ctc = nn.CTCLoss(blank=0, reduction="none")
        progress = {"history": [], "best_line_cer": 1e9, "best_word_cer": 1e9,
                    "stale_line_epochs": 0, "completed": []}
        if args.resume:
            checkpoint = paddle.load(str(args.output / "latest_state.pdparams"))
            model.set_state_dict(checkpoint["model"])
            restore_optimizer(model, optimizer, checkpoint)
            scaler.load_state_dict(checkpoint["scaler"])
            progress = checkpoint["progress"]
            print("RESUME " + json.dumps({"completed": progress["completed"]}), flush=True)
        else:
            paddle.save(model.state_dict(), str(args.output / "random_initialization.pdparams"))
            initial = evaluate(model, val_lines, characters, 4, args.output / "initial_random_val.json")
            print("INITIAL_RANDOM " + json.dumps(initial), flush=True)
        stages = [("word", word_train, args.word_epochs, args.word_batch, args.word_accumulate,
                   args.word_width, args.word_lr, 1),
                  ("line", line_train, args.line_epochs, args.line_batch, args.line_accumulate,
                   args.line_width, args.line_lr, 2)]
        for stage, rows, epochs, batch_size, accumulate, max_width, peak_lr, warmup in stages:
            if stage == "word" and any(item[0] == "line" for item in progress["completed"]):
                continue
            dataset = AffineImages(rows, encoding, max_width, args.height)
            status("loading_training_images", stage=stage, samples=len(rows), completed_epochs=len(progress["completed"]))
            for loaded, _ in enumerate(dataset.loader.map(dataset.get, range(len(rows))), 1):
                if loaded % 10000 == 0 or loaded == len(rows):
                    print(json.dumps({"event":"training_image_preflight", "stage":stage,
                                      "loaded":loaded,"samples":len(rows)}),flush=True)
            for epoch in range(1, epochs + 1):
                if [stage, epoch] in progress["completed"]:
                    continue
                seed_epoch(args.seed, stage, epoch)
                model.train()
                learning_rate = epoch_lr(peak_lr, epoch, epochs, warmup)
                optimizer.set_lr(learning_rate)
                schedule = batches(dataset, batch_size, True)
                total_loss, seen = 0., 0
                started = time.perf_counter()
                optimizer.clear_grad()
                last_temperature = None
                for step, indices in enumerate(schedule, 1):
                    if (step - 1) % accumulate == 0:
                        last_temperature = cool(args.max_temperature)
                        sample_weight = sum(len(group) for group in schedule[step-1:step-1+accumulate])
                    image, labels, lengths, label_lengths = dataset.batch(indices, True)
                    with paddle.amp.auto_cast(level="O1"):
                        logits = model(image, lengths)
                    loss = (ctc(logits.astype("float32").transpose([1, 0, 2]), labels,
                                lengths.cpu(), label_lengths) / label_lengths.astype("float32")).mean()
                    if not bool(paddle.isfinite(loss).item()):
                        raise FloatingPointError(f"Nonfinite CTC {stage}/{epoch}/{step}")
                    scaler.scale(loss * len(indices) / sample_weight).backward()
                    if step % accumulate == 0 or step == len(schedule):
                        scaler.step(optimizer)
                        scaler.update()
                        optimizer.clear_grad()
                    total_loss += float(loss.item()) * len(indices)
                    seen += len(indices)
                    if args.step_delay:
                        time.sleep(args.step_delay)
                    if step % 100 == 0 or step == len(schedule):
                        record = {"stage": stage, "epoch": epoch, "step": step, "steps": len(schedule),
                            "loss": total_loss / seen, "lr": learning_rate,
                            "seconds": round(time.perf_counter()-started, 1), "gpu_temperature": last_temperature}
                        status("training", **record, completed_epochs=len(progress["completed"]))
                        print(json.dumps(record), flush=True)
                status("validation", stage=stage, epoch=epoch, completed_epochs=len(progress["completed"]))
                # Keep a recoverable model even if validation itself fails.
                paddle.save(model.state_dict(), str(args.output / "before_validation.pdparams"))
                validation = evaluate(model, val_lines, characters, 4, args.output / f"{stage}_{epoch:03d}_val.json")
                word_metrics = evaluate(model, val_words, characters, 16, args.output / "word_val_probe.json")
                train_metrics = evaluate(model, train_probe, characters, 4, args.output / "train_probe.json")
                record = {"stage": stage, "epoch": epoch, "train_loss": total_loss / seen,
                    "lr": learning_rate, "train_probe_cer": train_metrics["cer"],
                    "word_validation": word_metrics, "validation": validation,
                    "elapsed_seconds": time.perf_counter()-started}
                improved = validation["cer"] < progress["best_line_cer"]
                if improved:
                    progress["best_line_cer"] = validation["cer"]
                    progress["stale_line_epochs"] = 0
                    pending = args.output / "best.pdparams.pending"
                    paddle.save(model.state_dict(), str(pending))
                    pending.replace(args.output / "best.pdparams")
                    atomic_json(args.output / "best_metrics.json", record)
                elif stage == "line":
                    progress["stale_line_epochs"] += 1
                if stage == "word" and word_metrics["cer"] < progress["best_word_cer"]:
                    progress["best_word_cer"] = word_metrics["cer"]
                    paddle.save(model.state_dict(), str(args.output / "best_word.pdparams"))
                progress["history"].append(record)
                progress["completed"].append([stage, epoch])
                save_training_state(args.output / "latest_state.pdparams", model, optimizer, scaler, progress)
                atomic_json(args.output / "history.json", progress["history"])
                status("epoch_completed", stage=stage, epoch=epoch, latest_validation=validation,
                       best_line_cer=progress["best_line_cer"], completed_epochs=len(progress["completed"]))
                print("EPOCH " + json.dumps(record), flush=True)
                if stage == "line" and epoch >= args.min_line_epochs and progress["stale_line_epochs"] >= args.patience:
                    print("EARLY_STOP " + str(progress["stale_line_epochs"]), flush=True)
                    break
            dataset.loader.shutdown(wait=True)
            if stage == "word":
                model.set_state_dict(paddle.load(str(args.output / "best_word.pdparams")))
                # A new optimization stage starts after choosing by word validation only.
                optimizer = paddle.optimizer.AdamW(learning_rate=args.line_lr, parameters=model.parameters(),
                    weight_decay=0.0001, grad_clip=nn.ClipGradByGlobalNorm(5.))
                scaler = paddle.amp.GradScaler(init_loss_scaling=128.)
        model.set_state_dict(paddle.load(str(args.output / "best.pdparams")))
        final_single = evaluate(model, val_lines, characters, 1, args.output / "best_single_val.json")
        final_batch = evaluate(model, val_lines, characters, 4, args.output / "best_batch_val.json")
        single_rows = json.loads((args.output / "best_single_val.json").read_text(encoding="utf-8"))["predictions"]
        batch_rows = json.loads((args.output / "best_batch_val.json").read_text(encoding="utf-8"))["predictions"]
        lookup = {row["image"]: row["prediction"] for row in single_rows}
        mismatches = sum(lookup[row["image"]] != row["prediction"] for row in batch_rows)
        if mismatches:
            raise RuntimeError(f"Batch/single mismatch on {mismatches} lines")
        result = {"status": "completed", "initialization": "random; no source checkpoint",
            "word_epochs_completed": sum(stage == "word" for stage, _ in progress["completed"]),
            "line_epochs_completed": sum(stage == "line" for stage, _ in progress["completed"]),
            "best_single_validation": final_single, "best_batch_validation": final_batch,
            "batch_single_mismatches": 0, "llm": False, "language_model": False,
            "official_test_evaluated": False, "checkpoint": str(args.output / "best.pdparams")}
        atomic_json(args.output / "result.json", result)
        status("completed", **{key: value for key, value in result.items() if key != "status"})
        print("RESULT " + json.dumps(result), flush=True)
    except BaseException as exc:
        status("interrupted" if isinstance(exc, KeyboardInterrupt) else "failed",
               error_type=type(exc).__name__, error=str(exc))
        raise


if __name__ == "__main__":
    main()
