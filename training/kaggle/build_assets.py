"""Package explicit training sources only; never include backend environment secrets."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile


SOURCES=('train_htr.py','context_htr.py','baseline_models.py','convtext_htr.py','convtext_targets.py',
    'htr_augmentation.py','train_context_scratch.py','training_io.py','paragraph_ctc.py',
    'full_corpus_runtime.py','train_full_corpus.py','eval_full_corpus.py')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--teacher',type=Path)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    training=Path(__file__).resolve().parents[1]
    with zipfile.ZipFile(args.output/'training_source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in SOURCES:z.write(training/name,name)
        z.write(training/'kaggle/cloud_worker.py','cloud_worker.py')
    summary=args.data/'summary.json'
    # The Kaggle worker removes its extracted image tree before packaging the
    # output.  Keep continuation packaging independent of that disposable tree
    # by reusing the provenance summary already retained in the assets dataset.
    if not summary.exists():
        summary=args.output/'original_data_summary.json'
    if not summary.exists():
        raise FileNotFoundError(f'No corpus summary at {args.data / "summary.json"} or {args.output / "original_data_summary.json"}')
    if summary != args.output/'original_data_summary.json':
        shutil.copyfile(summary,args.output/'original_data_summary.json')
    teacher_present=args.teacher is not None and (args.teacher/'metadata.json').exists()
    if teacher_present:
        with zipfile.ZipFile(args.output/'teacher.zip','w',zipfile.ZIP_DEFLATED) as z:
            for name in ('metadata.json','vectors.npy','contexts.json'):z.write(args.teacher/name,name)
    (args.output/'dataset-metadata.json').write_text(json.dumps({'title':'OCR Six Training Assets',
        'id':'bolong0916/ocr-six-training-assets','licenses':[{'name':'other'}],
        'description':'Private OCR training implementation and optional train-only LLM context targets. No credentials.'},indent=2))
    print(json.dumps({'source_files':len(SOURCES),'teacher_targets_ready':teacher_present,'contains_api_key':False}))


if __name__=='__main__':main()
