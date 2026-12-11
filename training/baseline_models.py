"""Four compact image-only OCR baselines sharing a masked CNN and CTC output.

These are controlled implementations, not claimed reproductions of published
CRNN, TCN or Transformer benchmark systems. No text encoder or LM is used.
"""
from train_htr import HTR, nn, paddle


BASELINES = {
    "crnn_lstm_v1": {"label": "CNN–BiLSTM–CTC", "architecture": "5-block masked CNN + 2-layer bidirectional LSTM(128) + CTC"},
    "crnn_gru_v1": {"label": "CNN–BiGRU–CTC", "architecture": "5-block masked CNN + 2-layer bidirectional GRU(128) + CTC"},
    "cnn_tcn_v1": {"label": "CNN–TCN–CTC", "architecture": "5-block masked CNN + 4 noncausal temporal convolution blocks, dilation 1/2/4/8 + CTC"},
    "cnn_transformer_v1": {"label": "CNN–Transformer–CTC", "architecture": "5-block masked CNN + 4 visual Transformer encoder blocks, dimension 256, 4 heads + CTC"},
}


def sequence_mask(x, lengths):
    return (paddle.arange(x.shape[1])[None, :] < lengths[:, None])[:, :, None].astype(x.dtype)


class TemporalBlock(nn.Layer):
    def __init__(self, dilation):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(256), nn.LayerNorm(256)
        self.conv1 = nn.Conv1D(256, 256, 3, dilation=dilation, padding=dilation)
        self.conv2 = nn.Conv1D(256, 256, 3, dilation=dilation, padding=dilation)
        self.dropout = nn.Dropout(0.2)

    def forward(self, x, lengths):
        mask = sequence_mask(x, lengths)
        z = self.conv1((self.norm1(x) * mask).transpose([0, 2, 1])).transpose([0, 2, 1])
        z = self.dropout(nn.functional.gelu(z)) * mask
        z = self.conv2((self.norm2(z) * mask).transpose([0, 2, 1])).transpose([0, 2, 1])
        return (x + self.dropout(nn.functional.gelu(z))) * mask


class TransformerBlock(nn.Layer):
    def __init__(self):
        super().__init__()
        self.norm1, self.norm2 = nn.LayerNorm(256), nn.LayerNorm(256)
        self.qkv = nn.Linear(256, 768)
        self.projection = nn.Linear(256, 256)
        self.ff1, self.ff2 = nn.Linear(256, 768), nn.Linear(768, 256)
        self.dropout = nn.Dropout(0.2)

    def forward(self, x, lengths):
        batch, steps, _ = x.shape
        valid = paddle.arange(steps)[None, :] < lengths[:, None]
        qkv = self.qkv(self.norm1(x)).reshape([batch, steps, 3, 4, 64]).transpose([2, 0, 3, 1, 4])
        query, key, value = qkv[0], qkv[1], qkv[2]
        scores = paddle.matmul(query.astype('float32'), key.astype('float32'), transpose_y=True) / 8.
        scores = paddle.where(valid[:, None, None, :], scores, paddle.full_like(scores, -1e4))
        weights = self.dropout(nn.functional.softmax(scores, axis=-1)).astype(value.dtype)
        context = paddle.matmul(weights, value).transpose([0, 2, 1, 3]).reshape([batch, steps, 256])
        x = x + self.dropout(self.projection(context))
        x = x + self.dropout(self.ff2(self.dropout(nn.functional.gelu(self.ff1(self.norm2(x))))))
        return x * valid[:, :, None].astype(x.dtype)


class SequenceBaseline(HTR):
    def __init__(self, classes, model_type):
        super().__init__(classes, padding_mode='masked')
        self.model_type = model_type
        if model_type == 'crnn_gru_v1':
            self.rnn = nn.GRU(256, 128, num_layers=2, direction='bidirectional', dropout=0.2)
        else:
            del self.rnn
            if model_type == 'cnn_tcn_v1':
                self.sequence = nn.LayerList([TemporalBlock(dilation) for dilation in (1, 2, 4, 8)])
            elif model_type == 'cnn_transformer_v1':
                self.sequence = nn.LayerList([TransformerBlock() for _ in range(4)])
            else:
                raise ValueError(f'Unsupported baseline: {model_type}')

    def forward(self, image, lengths):
        x = self.extract_features(image, lengths)
        if self.model_type == 'crnn_gru_v1':
            x, _ = self.rnn(x, sequence_length=lengths)
        else:
            if self.model_type == 'cnn_transformer_v1':
                position = paddle.arange(x.shape[1], dtype='float32')[:, None]
                divisor = paddle.exp(paddle.arange(0, 256, 2, dtype='float32') * (-9.210340371976184 / 256))
                angles = position * divisor[None, :]
                encoding = paddle.stack([paddle.sin(angles), paddle.cos(angles)], axis=-1).reshape([x.shape[1], 256])
                x = (x + encoding[None, :, :].astype(x.dtype)) * sequence_mask(x, lengths)
            for block in self.sequence:
                x = block(x, lengths)
        return self.head(self.dropout(x))


def make_baseline(classes, model_type):
    if model_type == 'crnn_lstm_v1':
        return HTR(classes, padding_mode='masked')
    if model_type not in BASELINES:
        raise ValueError(f'Unknown OCR baseline: {model_type}')
    return SequenceBaseline(classes, model_type)
