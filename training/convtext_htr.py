"""Visual ConvText recognizer with train-only LLM-context distillation targets.

Context vectors never enter the visual forward pass. At inference this model
predicts context from image features and needs neither text nor an LLM API.
"""
from baseline_models import SequenceBaseline,sequence_mask
from train_htr import nn,paddle


class HTRConvText(SequenceBaseline):
    def __init__(self,classes):
        super().__init__(classes,'cnn_tcn_v1')
        self.context_predictor=nn.Sequential(nn.LayerNorm(256),nn.Linear(256,384))
        self.context_projection=nn.Linear(384,256)
        self.context_gate=nn.Linear(256,256)
        self.context_predictions=[]

    def forward(self,image,lengths):
        x=self.extract_features(image,lengths)
        for block in self.sequence:x=block(x,lengths)
        valid=sequence_mask(x,lengths)
        pooled=(x*valid).sum(axis=1)/lengths[:,None].astype(x.dtype)
        predicted=paddle.nn.functional.normalize(self.context_predictor(pooled).astype('float32'),axis=-1)
        if self.training:self.context_predictions.append(predicted)
        contextual=self.context_projection(predicted.astype(x.dtype))[:,None,:]
        x=(x+paddle.nn.functional.sigmoid(self.context_gate(x))*contextual)*valid
        return self.head(self.dropout(x))
