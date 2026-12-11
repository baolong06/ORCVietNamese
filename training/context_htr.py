"""Image-only residual CNN + BiLSTM + masked visual self-attention + CTC.

This is a controlled adaptation, not an exact reproduction of a paper model.
The new residual branches start at zero to preserve a trained HTR's function.
"""
from train_htr import HTR, masked_group_norm, nn, paddle


def spatial_mask(x, widths):
    return (paddle.arange(x.shape[-1])[None, None, None, :]
            < widths[:, None, None, None]).astype(x.dtype)


class VisualResidual(nn.Layer):
    def __init__(self, channels):
        super().__init__()
        self.conv1 = nn.Conv2D(channels, channels, 3, padding=1, bias_attr=False)
        self.norm = nn.GroupNorm(8, channels)
        self.conv2 = nn.Conv2D(channels, channels, 3, padding=1,
            weight_attr=paddle.ParamAttr(initializer=nn.initializer.Constant(0)), bias_attr=False)

    def forward(self, x, widths):
        mask = spatial_mask(x, widths)
        residual = self.conv1(x * mask)
        residual = masked_group_norm(residual, widths, self.norm)
        residual = nn.functional.gelu(residual) * mask
        return (x + self.conv2(residual)) * mask


class VisualAttention(nn.Layer):
    def __init__(self, dimension=256, heads=4):
        super().__init__()
        self.dimension, self.heads = dimension, heads
        self.norm1 = nn.LayerNorm(dimension)
        self.qkv = nn.Linear(dimension, dimension * 3)
        zero = paddle.ParamAttr(initializer=nn.initializer.Constant(0))
        self.projection = nn.Linear(dimension, dimension, weight_attr=zero, bias_attr=zero)
        self.norm2 = nn.LayerNorm(dimension)
        self.ff1 = nn.Linear(dimension, dimension * 2)
        self.ff2 = nn.Linear(dimension * 2, dimension, weight_attr=zero, bias_attr=zero)
        self.dropout = nn.Dropout(0.2)

    def forward(self, x, lengths):
        batch, steps, dim = x.shape
        valid = paddle.arange(steps)[None, :] < lengths[:, None]
        position = paddle.arange(steps, dtype="float32")[:, None]
        divisor = paddle.exp(paddle.arange(0, dim, 2, dtype="float32") * (-9.210340371976184 / dim))
        angles = position * divisor[None, :]
        encoding = paddle.stack([paddle.sin(angles), paddle.cos(angles)], axis=-1).reshape([steps, dim])
        values = self.norm1(x) + encoding[None, :, :].astype(x.dtype) * 0.1
        qkv = self.qkv(values).reshape([batch, steps, 3, self.heads, dim // self.heads]).transpose([2, 0, 3, 1, 4])
        query, key, value = qkv[0], qkv[1], qkv[2]
        scores = paddle.matmul(query.astype("float32"), key.astype("float32"), transpose_y=True) / (dim // self.heads)**0.5
        scores = paddle.where(valid[:, None, None, :], scores, paddle.full_like(scores, -1e4))
        weights = self.dropout(nn.functional.softmax(scores, axis=-1)).astype(value.dtype)
        context = paddle.matmul(weights, value).transpose([0, 2, 1, 3]).reshape([batch, steps, dim])
        x = x + self.dropout(self.projection(context))
        x = x + self.dropout(self.ff2(self.dropout(nn.functional.gelu(self.ff1(self.norm2(x))))))
        return x * valid[:, :, None].astype(x.dtype)


class ContextHTR(HTR):
    def __init__(self, classes):
        super().__init__(classes, padding_mode="masked")
        self.visual_residual = nn.LayerList([VisualResidual(128), VisualResidual(192)])
        self.attention = nn.LayerList([VisualAttention(), VisualAttention()])

    def extract_features(self, image, lengths):
        widths = lengths * 4
        features = image
        pool_count = 0
        for layer in self.cnn:
            features = features * spatial_mask(features, widths)
            if isinstance(layer, nn.GroupNorm):
                features = masked_group_norm(features, widths, layer)
            else:
                features = layer(features)
                if isinstance(layer, nn.MaxPool2D):
                    stride = layer.stride
                    widths = widths // (stride if isinstance(stride, int) else stride[-1])
                    pool_count += 1
                    if pool_count in (3, 4):
                        features = self.visual_residual[pool_count - 3](features, widths)
        features = features * spatial_mask(features, widths)
        return features.squeeze(2).transpose([0, 2, 1])

    def forward(self, image, lengths):
        features = self.extract_features(image, lengths)
        sequence, _ = self.rnn(features, sequence_length=lengths)
        for layer in self.attention:
            sequence = layer(sequence, lengths)
        return self.head(self.dropout(sequence))

    def load_base(self, state):
        complete = self.state_dict()
        for key, value in state.items():
            if key not in complete or list(complete[key].shape) != list(value.shape):
                raise ValueError(f"Incompatible base weight: {key}")
            complete[key] = value
        self.set_state_dict(complete)


def model_from_provenance(provenance):
    classes = len(provenance["alphabet"]) + 1
    architecture = provenance.get("model_type", "htr")
    if architecture == "context_htr_v1":
        return ContextHTR(classes)
    if architecture == 'htr_convtext_v1':
        from convtext_htr import HTRConvText
        return HTRConvText(classes)
    from baseline_models import BASELINES, make_baseline
    if architecture in BASELINES:
        return make_baseline(classes, architecture)
    if architecture != "htr":
        raise ValueError(f"Unknown model type: {architecture}")
    return HTR(classes, provenance.get("padding_mode", "legacy"))
