"""Evaluate the selected full-corpus checkpoint, separately for all three image levels."""
import argparse
import json
from pathlib import Path

from train_htr import paddle
from context_htr import model_from_provenance
from full_corpus_runtime import datasets,evaluate_all
from train_context_scratch import atomic_json,sha256


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Evaluation exists; preserve it')
    provenance=json.loads((args.run/'provenance.json').read_text(encoding='utf-8'))
    summary=json.loads((args.data/'summary.json').read_text(encoding='utf-8'))
    if provenance['data_summary']!=summary:raise ValueError('Evaluation data differs from training protocol')
    for name,checksum in summary['files_sha256'].items():
        if sha256(args.data/name)!=checksum:raise ValueError(f'Manifest drift: {name}')
    paddle.set_device('gpu:0')
    model=model_from_provenance(provenance)
    model.set_state_dict(paddle.load(str(args.run/'best.pdparams')))
    alphabet=provenance['alphabet'];encoding={c:i+1 for i,c in enumerate(alphabet)}
    metrics=evaluate_all(model,datasets(args.data,'test',encoding),alphabet,args.output)
    document=json.loads(args.output.read_text(encoding='utf-8'))
    document['provenance']={'checkpoint_sha256':sha256(args.run/'best.pdparams'),
        'manifests_sha256':summary['files_sha256'],'split':'test','llm':False,'language_model':False}
    atomic_json(args.output,document)
    print(json.dumps(metrics),flush=True)


if __name__=='__main__':main()
