"""Import verified Kaggle checkpoints and test results for the local web demo."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

MODELS = ('crnn_lstm_v1', 'crnn_gru_v1', 'context_htr_v1', 'cnn_tcn_v1',
          'htr_convtext_v1', 'cnn_transformer_v1')
FILES = ('best.pdparams', 'provenance.json', 'result.json', 'best_metrics.json',
         'test_results.json', 'history.json', 'status.json')


def deploy(archive, destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError('Destination already exists; preserve the deployed models.')
    with zipfile.ZipFile(archive) as source:
        records = {}
        for model in MODELS:
            provenance = json.loads(source.read(f'{model}/provenance.json'))
            result = json.loads(source.read(f'{model}/result.json'))
            test = json.loads(source.read(f'{model}/test_results.json'))
            history = json.loads(source.read(f'{model}/history.json'))
            digest = hashlib.sha256()
            with source.open(f'{model}/best.pdparams') as weights:
                for block in iter(lambda: weights.read(1024 * 1024), b''):
                    digest.update(block)
            if not (provenance['model_type'] == model and result['status'] == 'completed'
                    and result['full_corpus'] and not result['smoke']
                    and result['official_test_evaluated'] and not result['language_model']
                    and not result['llm_required_at_inference']
                    and result['word_epochs_completed'] == 5 and result['joint_epochs_completed'] == 60
                    and len(history) == 65 and result['batch_single_mismatches'] == 0):
                raise ValueError(f'Incomplete or incompatible model: {model}')
            if not (digest.hexdigest() == result['checkpoint_sha256'] == test['provenance']['checkpoint_sha256']
                    and test['metrics'] == result['test_by_kind']
                    and test['provenance']['manifests_sha256'] == provenance['manifest_sha256']
                    and test['provenance']['split'] == 'test'):
                raise ValueError(f'Checkpoint/test provenance mismatch: {model}')
            for name, checksum in provenance['source_hashes'].items():
                if (Path(name).name != name or
                        hashlib.sha256(source.read('_frozen_source/' + name)).hexdigest() != checksum or
                        hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != checksum):
                    raise ValueError(f'Training source differs from deployed runtime: {name}')
            records[model] = (provenance, result)
        first = records[MODELS[0]][0]
        if any(p['data_summary'] != first['data_summary'] or p['manifest_sha256'] != first['manifest_sha256']
               for p, _ in records.values()):
            raise ValueError('Models do not share a dataset and split.')
        destination.mkdir(parents=True)
        for model, (provenance, result) in records.items():
            run = destination / model
            run.mkdir()
            for name in FILES:
                with source.open(f'{model}/{name}') as reader, (run / name).open('wb') as writer:
                    for block in iter(lambda: reader.read(1024 * 1024), b''):
                        writer.write(block)
            write(run / 'deployment.json', {
                'checkpoint_sha256': result['checkpoint_sha256'], 'selected_epoch': result['selected_epoch'],
                'model_type': model, 'source_archive': str(Path(archive).resolve()),
                'test_macro_cer': result['test_macro_cer'],
            })
        write(destination / 'protocol.json', {
            'version': 2, 'smoke': False, 'models': list(MODELS),
            'dataset_summary': first['data_summary'], 'manifest_sha256': first['manifest_sha256'],
            'word_epochs': 5, 'joint_epochs': 60, 'default_model': MODELS[0],
        })
        write(destination / 'suite_status.json', {'status': 'completed', 'models': list(MODELS)})
    return {model: {'epoch': result['selected_epoch'], 'test_macro_cer': result['test_macro_cer'],
                    'checkpoint_sha256': result['checkpoint_sha256']} for model, (_, result) in records.items()}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--destination', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(deploy(args.archive, args.destination), indent=2))
