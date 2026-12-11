"""Load text teacher vectors for training examples only, never for visual inference."""
import hashlib
import json
from pathlib import Path

from train_htr import np,paddle


def document_from_path(path):
    path=Path(path)
    if path.parent.parent.name!='train_data':raise ValueError('Context loss may only access train images')
    return 'train_data/'+path.parent.name


def load_targets(folder,summary):
    folder=Path(folder)
    metadata=json.loads((folder/'metadata.json').read_text(encoding='utf-8'))
    expected=summary.get('source_files_sha256',summary['files_sha256'])['paragraph_train.jsonl']
    if metadata.get('split')!='train' or metadata.get('train_paragraph_manifest_sha256')!=expected:
        raise ValueError('Teacher targets do not match the training partition')
    if hashlib.sha256((folder/'vectors.npy').read_bytes()).hexdigest()!=metadata['vectors_sha256']:
        raise ValueError('Teacher vector checksum mismatch')
    vectors=np.load(folder/'vectors.npy',allow_pickle=False)
    if vectors.shape!=(len(metadata['documents']),384) or not np.isfinite(vectors).all():raise ValueError('Invalid teacher vectors')
    return dict(zip(metadata['documents'],vectors)),metadata


def auxiliary_loss(predictions,paths,targets):
    if not predictions:raise ValueError('ConvText image context branch produced no predictions')
    vectors=paddle.concat(predictions,axis=0).astype('float32')
    if len(paths)==1:
        target=np.stack([targets[document_from_path(paths[0])]]*vectors.shape[0])
    else:
        target=np.stack([targets[document_from_path(path)] for path in paths])
    if target.shape!=tuple(vectors.shape):raise ValueError('Context target batch shape mismatch')
    target=paddle.to_tensor(target,place=vectors.place)
    return (1.-(paddle.nn.functional.normalize(vectors,axis=-1)*target).sum(axis=-1)).mean()
