"""Check real full-paragraph forward/backward on the largest training strip."""
import argparse
import gc
import json
from pathlib import Path

from train_htr import paddle,nn,np
from context_htr import model_from_provenance
from full_corpus_runtime import records,ParagraphImages,forward,normalized_ctc_loss
from run_full_suite import MODELS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Preserve the existing stress report')
    paddle.set_device('gpu:0')
    alphabet=json.loads((args.data/'alphabet.json').read_text(encoding='utf-8'))
    encoding={c:i+1 for i,c in enumerate(alphabet)}
    row=max(records(args.data/'paragraph_train.jsonl'),key=lambda r:r['ctc_frames'])
    dataset=ParagraphImages([(row['path'],row['text'])],encoding)
    result={'gpu':paddle.device.cuda.get_device_name(),'frames':row['ctc_frames'],
            'detected_lines':row['detected_lines'],'label_characters':len(row['text']),'models':{}}
    for model_type in MODELS:
        model=model_from_provenance({'model_type':model_type,'alphabet':alphabet,'padding_mode':'masked'})
        model.train()
        with paddle.amp.auto_cast(level='O1'):
            logits,labels,lengths,label_lengths=forward(model,'paragraph',dataset,[0],len(alphabet)+1)
        loss=normalized_ctc_loss(nn.CTCLoss(blank=0,reduction='none'),logits,labels,lengths,label_lengths,'paragraph')
        loss.backward()
        assert bool(paddle.isfinite(loss).item())
        assert all(p.grad is not None and bool(paddle.isfinite(p.grad).all().item()) for p in model.parameters())
        result['models'][model_type]={'finite_loss_and_gradients':True,'loss':float(loss.item()),
            'memory_allocated_mb':round(paddle.device.cuda.memory_allocated()/1024**2,1)}
        print(json.dumps({model_type:result['models'][model_type]}),flush=True)
        del model,logits,loss,labels,lengths,label_lengths;gc.collect();paddle.device.cuda.empty_cache()
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
