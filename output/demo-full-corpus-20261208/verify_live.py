import argparse
import json
from pathlib import Path
import sys
import time
import urllib.request

from gradio_client import Client, handle_file

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://127.0.0.1:7861')
args = parser.parse_args()
catalog = json.load(urllib.request.urlopen(args.url + '/api/comparison'))
assert len(catalog['models']) == 6 and all(model['ready'] for model in catalog['models'])
client = Client(args.url + '/gradio', verbose=False)
evidence = {'url': args.url, 'models': catalog['models'], 'cases': []}
destination = Path(__file__).with_name('live-verification.json')
for model in catalog['models']:
    run = ROOT / 'models/full-corpus-20261208' / model['model_type']
    result = json.loads((run / 'result.json').read_text(encoding='utf-8'))
    test = json.loads((run / 'test_results.json').read_text(encoding='utf-8'))
    for kind in ('word', 'line', 'paragraph'):
        sample = test['results'][kind]['predictions'][0]
        image = ROOT / 'dataset' / sample['image'].split('/dataset/', 1)[1]
        assert image.is_file(), image
        started = time.monotonic()
        response = client.predict(handle_file(str(image)), model['key'], False, False, kind, api_name='/infer_unit')
        case = {'model': model['model_type'], 'unit': kind, 'image': str(image),
                'ok': response['ok'], 'seconds': round(time.monotonic() - started, 2)}
        if response['ok']:
            row = response['results'][0]
            case.update(text=row['text'], expected=sample['prediction'],
                        exact_saved_prediction=row['text'] == sample['prediction'],
                        checkpoint_matches=row.get('checkpoint_sha256') == result['checkpoint_sha256'],
                        llm_disabled=response['llm']['status'] == 'disabled',
                        has_preview=bool(response.get('processed_image')))
        else:
            case['error'] = response['error']
        evidence['cases'].append(case)
        destination.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({k: v for k, v in case.items() if k not in ('image', 'text', 'expected')}, ensure_ascii=False), flush=True)
evidence['passed'] = all(case.get('ok') and case.get('exact_saved_prediction')
                         and case.get('checkpoint_matches') and case.get('llm_disabled')
                         and case.get('has_preview') for case in evidence['cases'])
destination.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
assert evidence['passed'], 'See live-verification.json for failed cases.'
print('PASSED: 18 model/image-level cases reproduce saved test predictions.', flush=True)
