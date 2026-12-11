"""Capture real intermediate tensors for one deployed BiLSTM test image."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT.parents[1]
sys.path.insert(0,str(PROJECT/'training'))
from train_htr import Images,greedy,np,paddle
from context_htr import model_from_provenance
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
run=PROJECT/'models/full-corpus-20261208/crnn_lstm_v1'
p=json.loads((run/'provenance.json').read_text(encoding='utf-8'))
checkpoint=run/'best.pdparams'
assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()=='19e5e7fe94b0afc54e441b1ff0f1faba0bd4bad96eee876b5c786c749d3de8f9'
paddle.set_device('gpu:0');model=model_from_provenance(p);model.set_state_dict(paddle.load(str(checkpoint)));model.eval()
path=PROJECT/'dataset/UIT_HWDB_line/UIT_HWDB_line/train_data/1/9.jpg'
pixels=Images([(str(path),'')],{},1536,80).get(0)
data=paddle.to_tensor((1-pixels.astype('float32')/127.5)[None,None])
lengths=paddle.to_tensor([pixels.shape[1]//4],dtype='int64')
with paddle.no_grad():
 features=model.extract_features(data,lengths)
 sequence,_=model.rnn(features,sequence_length=lengths)
 logits=model.head(sequence)
 probs=paddle.nn.functional.softmax(logits,axis=-1)
 text=greedy(logits,lengths,p['alphabet'])[0]
assert text=='thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.'
assets=ROOT/'assets'
Image.open(path).convert('RGB').save(assets/'input.png')
Image.fromarray(pixels).save(assets/'normalized.png')
f=features.numpy()[0].T
f=(f-np.percentile(f,2))/(np.percentile(f,98)-np.percentile(f,2));f=np.clip(f,0,1)
rgb=np.stack([240*(1-f)+22*f,247*(1-f)+99*f,255*(1-f)+218*f],axis=-1).astype('uint8')
Image.fromarray(rgb).resize((800,240)).save(assets/'features.png')
best=probs.numpy()[0].argmax(-1).tolist();groups=[]
for c in best:
 if not groups or groups[-1][0]!=c:groups.append([c,1])
 else:groups[-1][1]+=1
prefix=[];count=0
for c,n in groups:
 prefix.append({'symbol':p['alphabet'][c-1] if c else 'blank','frames':n})
 if c:count+=1
 if count==5:break
# A readable path illustrating the exact initial top-1 character groups.
trace={'image':str(path),'original_size':list(Image.open(path).size),'normalized_size':[pixels.shape[1],pixels.shape[0]],
       'input_shape':list(data.shape),'feature_shape':list(features.shape),'sequence_shape':list(sequence.shape),'logit_shape':list(logits.shape),
       'alphabet_size':len(p['alphabet']),'text':text,'top1_prefix_groups':prefix}
(ROOT/'trace.json').write_text(json.dumps(trace,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(trace,ensure_ascii=False))
