"""Package image archives and portable split manifests for private Kaggle training."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2];args.output.mkdir(parents=True,exist_ok=True)
    metadata={'title':'UIT HWDB OCR Packed 20261202','id':'bolong0916/uit-hwdb-ocr-packed-20261202',
              'licenses':[{'name':'other'}],'description':'Private working snapshot for OCR research. Original UIT-HWDB attribution retained in the packaged README. No API credentials.'}
    (args.output/'dataset-metadata.json').write_text(json.dumps(metadata,indent=2))
    manifest=json.loads((root/'dataset/manifest.json').read_text(encoding='utf-8'))
    for part in manifest['parts']:
        source=root/'dataset'/part['archive'];target=args.output/(source.name+'.bin')
        if sha(source)!=part['archive_sha256']:raise ValueError('Image archive hash mismatch')
        if not target.exists():shutil.copyfile(source,target)
    portable=args.output/'data';portable.mkdir(exist_ok=True)
    original=json.loads((args.data/'summary.json').read_text(encoding='utf-8'))
    for source in args.data.glob('*.jsonl'):
        output=[]
        for line in source.read_text(encoding='utf-8').splitlines():
            row=json.loads(line)
            path=Path(row['path'])
            relative=path.relative_to(root/'dataset').as_posix()
            row['path']='@DATASET@/'+relative
            output.append(row)
        (portable/source.name).write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in output),encoding='utf-8')
    shutil.copyfile(args.data/'alphabet.json',portable/'alphabet.json')
    original['source_windows_summary_sha256']=sha(args.data/'summary.json')
    original['source_files_sha256']=dict(original['files_sha256'])
    original['path_format']='@DATASET@ relative; resolve and rehash inside Kaggle'
    original['files_sha256']={p.name:sha(p) for p in portable.iterdir() if p.is_file() and p.name!='summary.json'}
    (portable/'summary.json').write_text(json.dumps(original,ensure_ascii=False,indent=2))
    with zipfile.ZipFile(args.output/'portable_manifests.zip.bin','w',zipfile.ZIP_DEFLATED) as z:
        for p in portable.iterdir():z.write(p,'data/'+p.name)
    shutil.rmtree(portable)
    shutil.copyfile(root/'dataset/README.md',args.output/'ATTRIBUTION.md')
    print(json.dumps({'bundle':str(args.output),'image_count':original['total_images'],'archives':len(manifest['parts'])}))


if __name__=='__main__':main()
