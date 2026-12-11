"""Account for every current word/line/paragraph image with shared source-group splits."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import unicodedata
import numpy as np

from PIL import Image
from prepare_htr import vietnamese_inventory
from paragraph_ctc import paragraph_lines


def normalize(text):
    return ' '.join(unicodedata.normalize('NFC', text).split())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_image(row):
    contents=Path(row['path']).read_bytes()
    row['image_sha256']=hashlib.sha256(contents).hexdigest()
    with Image.open(io.BytesIO(contents)) as im:
        im.load();row['width'],row['height']=im.size
        if row['kind']=='paragraph':
            lines=paragraph_lines(np.asarray(im.convert('L')))
            frames=sum(x.shape[1]//4 for x in lines)+3*(len(lines)-1)
            text=row['text'];required=len(text)+sum(a==b for a,b in zip(text,text[1:]))
            if frames<required:
                raise ValueError(f"Image-only paragraph geometry is CTC-infeasible: {row['path']}, {frames} < {required}")
            row.update(detected_lines=len(lines),ctc_frames=frames)
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,required=True)
    parser.add_argument('--source-groups',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    if args.output.exists(): raise ValueError('Output exists; preserve it and choose a new dataset snapshot')
    args.output.mkdir(parents=True)
    with args.source_groups.open(encoding='utf-8-sig',newline='') as f: grouped=list(csv.DictReader(f))
    documents={}
    for r in grouped:
        assigned='test' if r['split']=='exclude' else r['split']
        value=(r['group'],assigned)
        if r['source_document'] in documents and documents[r['source_document']]!=value:
            raise ValueError('Inconsistent source grouping')
        documents[r['source_document']]=value
    parent={g:g for g,_ in documents.values()}
    def find(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    seen_hash={}; rows=[]
    for kind in ('word','line','paragraph'):
        base=args.dataset/f'UIT_HWDB_{kind}'/f'UIT_HWDB_{kind}'
        count=0;pending=[]
        for partition in ('train_data','test_data'):
            for folder in sorted((base/partition).iterdir()):
                if not folder.is_dir():continue
                doc=f'{partition}/{folder.name}'
                if doc not in documents:raise ValueError(f'Unmapped source document: {doc}')
                labels=json.loads((folder/'label.json').read_text(encoding='utf-8-sig'))
                images={p.name for p in folder.glob('*.jpg')}
                if images!=set(labels):raise ValueError(f'Image/label mismatch: {folder}')
                for name,raw in sorted(labels.items()):
                    text=normalize(raw)
                    if not text:raise ValueError(f'Empty label: {folder/name}')
                    path=(folder/name).resolve()
                    group,split=documents[doc]
                    row={'path':str(path),'kind':kind,'text':text,'document':doc,'group':group,
                         'split':split,'original_partition':partition}
                    pending.append(row)
        with ThreadPoolExecutor(max_workers=8) as executor:
            for row in executor.map(inspect_image,pending):
                sha,group=row['image_sha256'],row['group']
                if sha in seen_hash:union(group,seen_hash[sha])
                else:seen_hash[sha]=group
                rows.append(row);count+=1
                if count%10000==0:print(json.dumps({'kind':kind,'checked':count}),flush=True)
        print(json.dumps({'kind':kind,'checked':count,'complete':True}),flush=True)
    # Exact duplicate images and near-duplicate document groups always stay together.
    priorities={'train':0,'val':1,'test':2}; assignments={}
    for group,split in documents.values():
        key=find(group)
        if priorities[split]>priorities.get(assignments.get(key,''),-1):assignments[key]=split
    for row in rows:row['group']=find(row['group']);row['split']=assignments[row['group']]
    for field in ('group','image_sha256'):
        observed=defaultdict(set)
        for r in rows:observed[r[field]].add(r['split'])
        if any(len(s)>1 for s in observed.values()):raise AssertionError(f'Cross-split leakage: {field}')
    alphabet=sorted(vietnamese_inventory()|set(''.join(r['text'] for r in rows if r['split']=='train')))
    known=set(alphabet)
    unknown=Counter(c for r in rows if r['split']!='train' for c in set(r['text'])-known)
    if unknown:raise ValueError(f'Heldout OOV characters require an explicit fixed inventory update: {dict(unknown)}')
    (args.output/'alphabet.json').write_text(json.dumps(alphabet,ensure_ascii=False),encoding='utf-8')
    (args.output/'all.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    counts={}
    for split in ('train','val','test'):
        selected=[r for r in rows if r['split']==split]
        counts[split]=dict(Counter(r['kind'] for r in selected))
        for kind in ('word','line','paragraph'):
            (args.output/f'{kind}_{split}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in selected if r['kind']==kind),encoding='utf-8')
    summary={'version':2,'corpora':['word','line','paragraph'],'total_images':len(rows),
        'total_by_kind':dict(Counter(r['kind'] for r in rows)),'split_counts':counts,'excluded_images':0,
        'group_counts':{s:len({r['group'] for r in rows if r['split']==s}) for s in counts},
        'shared_source_grouping_sha256':digest(args.source_groups),'alphabet_size':len(alphabet),
        'original_test_kept_heldout':True,'test_overlap_train_documents':'held out with their source group, never discarded or trained',
        'paragraph_pipeline':'image-only row projection; full paragraph transcript CTC; no reference-based line boundaries',
        'paragraph_detected_lines':dict(Counter(r['detected_lines'] for r in rows if r['kind']=='paragraph')),
        'files_sha256':{p.name:digest(p) for p in args.output.iterdir() if p.is_file()}}
    (args.output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
