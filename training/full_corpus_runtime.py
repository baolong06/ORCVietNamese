"""Common image/transcript runtime for word, line and segmented-paragraph CTC."""
from collections import OrderedDict
import json
from pathlib import Path
import time
import unicodedata

from train_htr import Images, batches, greedy, np, paddle, Levenshtein
from htr_augmentation import AffineImages
from paragraph_ctc import read_paragraph, paragraph_logits


KINDS=('word','line','paragraph')


def text_normalize(text):
    return ' '.join(unicodedata.normalize('NFC',text).split())


def records(path):
    return [json.loads(row) for row in Path(path).read_text(encoding='utf-8').splitlines() if row]


class ParagraphImages:
    def __init__(self, rows, encoding, width=1536, height=80):
        self.rows,self.encoding,self.width,self.height=rows,encoding,width,height
        self.cache=OrderedDict()

    def get(self,index):
        if index not in self.cache:
            self.cache[index]=read_paragraph(self.rows[index][0],self.height,self.width)
            if len(self.cache)>128:self.cache.popitem(last=False)
        return self.cache[index]


def datasets(data, split, encoding, augment=False, limit=None):
    result={}
    for kind in KINDS:
        rows=[(r['path'],r['text']) for r in records(Path(data)/f'{kind}_{split}.jsonl')]
        if limit:rows=rows[:limit]
        if kind=='paragraph':result[kind]=ParagraphImages(rows,encoding)
        else:
            cls=AffineImages if augment else Images
            result[kind]=cls(rows,encoding,384 if kind=='word' else 1536,80)
    return result


def forward(model,kind,dataset,indices,classes,augment=False):
    if kind!='paragraph':
        image,labels,lengths,label_lengths=dataset.batch(indices,augment)
        return model(image,lengths),labels,lengths,label_lengths
    if len(indices)!=1:raise ValueError('One full paragraph per microbatch on the 8 GB GPU')
    index=indices[0]
    lines=dataset.get(index)
    if augment:
        scale=np.random.uniform(.9,1.1);shift=np.random.uniform(-5,5)
        lines=[np.clip(line.astype('float32')*scale+shift,0,255).astype('uint8') for line in lines]
    logits=paragraph_logits(model,lines,classes,dataset.encoding[' '])
    label=[dataset.encoding[c] for c in dataset.rows[index][1]]
    labels=paddle.to_tensor([label],dtype='int32')
    lengths=paddle.to_tensor([logits.shape[1]],dtype='int64')
    label_lengths=paddle.to_tensor([len(label)],dtype='int64')
    return logits,labels,lengths,label_lengths


class ParagraphCTC(paddle.autograd.PyLayer):
    @staticmethod
    def forward(ctx,scores,labels,input_lengths,target_lengths):
        # Tensor.cpu() does not preserve the Paddle autograd edge. Compute the
        # exact CPU CTC VJP here and explicitly return it to the GPU in backward.
        with paddle.enable_grad():
            cpu_scores=paddle.to_tensor(scores.numpy(),place=paddle.CPUPlace(),stop_gradient=False)
            cpu_labels=paddle.to_tensor(labels,place=paddle.CPUPlace(),dtype='int32')
            cpu_lengths=paddle.to_tensor(input_lengths,place=paddle.CPUPlace(),dtype='int64')
            cpu_targets=paddle.to_tensor(target_lengths,place=paddle.CPUPlace(),dtype='int64')
            loss=(paddle.nn.CTCLoss(blank=0,reduction='none')(cpu_scores,cpu_labels,cpu_lengths,cpu_targets) /
                  cpu_targets.astype('float32')).mean()
            gradient=paddle.grad(loss,cpu_scores)[0]
        ctx.save_for_backward(paddle.to_tensor(gradient.numpy(),place=scores.place))
        return paddle.to_tensor(loss.detach().numpy(),place=scores.place)

    @staticmethod
    def backward(ctx,upstream):
        (gradient,)=ctx.saved_tensor()
        return upstream*gradient


def normalized_ctc_loss(ctc,logits,labels,lengths,label_lengths,kind):
    scores=logits.astype('float32').transpose([1,0,2])
    if kind=='paragraph':
        # The CUDA warp-CTC implementation rejects some long paragraph targets.
        # Keep the complete target and copy only the differentiable CTC operation
        # to CPU; the visual network, its backward pass and optimizer stay on GPU.
        return ParagraphCTC.apply(scores,labels.numpy(),lengths.numpy(),label_lengths.numpy())
    return (ctc(scores,labels,lengths.cpu(),label_lengths)/label_lengths.astype('float32')).mean()


def evaluate_all(model, units, alphabet, output, batch_size=None):
    model.eval();all_results={};started=time.monotonic()
    for kind,dataset in units.items():
        predictions=[]
        schedule=([[i] for i in range(len(dataset.rows))] if kind=='paragraph'
                  else batches(dataset,batch_size or (16 if kind=='word' else 4),False))
        with paddle.no_grad():
            for indices in schedule:
                logits,_,lengths,_=forward(model,kind,dataset,indices,len(alphabet)+1)
                texts=greedy(logits,lengths,alphabet)
                for index,prediction in zip(indices,texts):
                    path,target=dataset.rows[index]
                    predictions.append({'image':path,'target':target,'prediction':text_normalize(prediction)})
        chars=sum(Levenshtein.distance(r['target'],r['prediction']) for r in predictions)
        words=sum(Levenshtein.distance(r['target'].split(),r['prediction'].split()) for r in predictions)
        all_results[kind]={'metrics':{'samples':len(predictions),'cer':chars/sum(len(r['target']) for r in predictions),
            'wer':words/sum(len(r['target'].split()) for r in predictions),
            'exact_match':sum(r['target']==r['prediction'] for r in predictions)/len(predictions),
            'character_errors':chars,'word_errors':words,'decoder':'greedy CTC; no language model'},'predictions':predictions}
    metrics={kind:result['metrics'] for kind,result in all_results.items()}
    document={'metrics':metrics,'macro_cer':sum(m['cer'] for m in metrics.values())/len(metrics),
              'llm':False,'language_model':False,'elapsed_seconds':time.monotonic()-started,'results':all_results}
    Path(output).write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return {k:v for k,v in document.items() if k!='results'}
