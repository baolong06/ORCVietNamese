"""Paired exploratory validation of OCR candidates with and without n-gram evidence."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'viz/backend'))
from dotenv import load_dotenv
from llm_correction import correct_ocr, LLMConfig
from ngram_language import NgramModel, DEFAULT_MODEL, TRAIN_SHA256


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, first in enumerate(a, 1):
        following = [i]
        for j, second in enumerate(b, 1):
            following.append(min(following[-1]+1, row[j]+1, row[j-1]+(first != second)))
        row = following
    return row[-1]


def metrics(rows, predictions):
    refs = [row['reference'] for row in rows]
    chars = sum(distance(ref, text) for ref, text in zip(refs, predictions))
    words = sum(distance(ref.split(), text.split()) for ref, text in zip(refs, predictions))
    return {'samples': len(rows), 'character_errors': chars, 'word_errors': words,
            'cer': chars / sum(map(len, refs)), 'wer': words / sum(len(ref.split()) for ref in refs),
            'exact_lines': sum(ref == text for ref, text in zip(refs, predictions))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidates', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--api-samples', type=int, default=8)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    if args.output.exists():
        raise ValueError('Output exists; choose a new path')
    cache = json.loads(args.candidates.read_text(encoding='utf-8'))
    if cache.get('split') != 'val' or cache.get('labels_used_for_input') is not False:
        raise ValueError('Use a reference-blind validation candidate cache')
    model = NgramModel(json.loads(DEFAULT_MODEL.read_text(encoding='utf-8')))
    rows = cache['rows']
    all_candidates = [[{'text': r['ocr']['text']}] + r['ocr']['visual_candidates'] for r in rows]
    variants = {
        'greedy': [r['ocr']['text'] for r in rows],
        'visual_beam_top1': [r['ocr']['visual_candidates'][0]['text'] for r in rows],
        'ngram_only_diagnostic': [max(c, key=lambda item:model.score(item['text'])['ngram_mean_log_probability'])['text']
                                  for c in all_candidates],
        'candidate_oracle_diagnostic': [min(c, key=lambda item:distance(r['reference'],item['text']))['text']
                                         for r, c in zip(rows, all_candidates)],
    }
    report = {'date': '2026-12-01', 'scope': 'Exploratory validation subset, not independent test or training metric',
              'seed': cache['seed'], 'count': len(rows), 'split': 'val',
              'candidate_checkpoint_sha256': cache['checkpoint_sha256'],
              'validation_manifest_sha256': cache['manifest_sha256'], 'train_manifest_sha256': TRAIN_SHA256,
              'ngram_content_sha256': model.metadata['content_sha256'],
              'all_rows': {name:metrics(rows, predictions) for name,predictions in variants.items()},
              'notes': ['N-gram-only and oracle are diagnostics, not deployed policies.',
                        'References are used only for scoring, never for retrieval, candidates or API input.',
                        'No tuning on this subset; punctuation and whitespace count in CER/WER.']}
    if args.live:
        load_dotenv(ROOT/'viz/backend/.env')
        # A bounded experiment timeout; the server keeps its configured timeout.
        os.environ['OCR_LLM_TIMEOUT'] = '60'
        config = LLMConfig.from_env()
        subset = rows[:args.api_samples]
        report['api_model'] = config.model
        report['api_subset_indices'] = [r['validation_index'] for r in subset]
        report['paired'] = {}
        outputs = {}
        # Both conditions use the same prompt and OCR/embedding evidence. Only the
        # numeric n-gram fields change; candidate order/IDs are preserved.
        for name, enabled in (('without_ngram','0'), ('with_ngram','1')):
            os.environ['OCR_NGRAM_ENABLED'] = enabled
            with ThreadPoolExecutor(max_workers=2) as executor:
                outcomes = list(executor.map(lambda r:correct_ocr([r['ocr']],True), subset))
            predictions = [outcome['text'] if outcome['status'] in ('applied','unchanged') else r['ocr']['text']
                           for r,outcome in zip(subset,outcomes)]
            report['paired'][name] = {**metrics(subset,predictions),
                'successful_requests': sum(o['status'] in ('applied','unchanged') for o in outcomes),
                'improved_vs_greedy': sum(distance(r['reference'],p) < distance(r['reference'],r['ocr']['text'])
                                          for r,p in zip(subset,predictions)),
                'worsened_vs_greedy': sum(distance(r['reference'],p) > distance(r['reference'],r['ocr']['text'])
                                          for r,p in zip(subset,predictions))}
            outputs[name] = {'predictions':predictions,'outcomes':outcomes}
            print(json.dumps({name: report['paired'][name]}, ensure_ascii=False),flush=True)
        report['paired']['greedy'] = metrics(subset,[r['ocr']['text'] for r in subset])
        baseline, augmented = outputs['without_ngram']['predictions'], outputs['with_ngram']['predictions']
        report['paired_changes'] = {
            'improved': sum(distance(r['reference'],b)<distance(r['reference'],a) for r,a,b in zip(subset,baseline,augmented)),
            'worsened': sum(distance(r['reference'],b)>distance(r['reference'],a) for r,a,b in zip(subset,baseline,augmented)),
            'same_error_count': sum(distance(r['reference'],b)==distance(r['reference'],a) for r,a,b in zip(subset,baseline,augmented))}
        report['api_cases'] = [{'validation_index':r['validation_index'],'reference':r['reference'],
                                'ocr':r['ocr'],'without_ngram':outputs['without_ngram']['outcomes'][i],
                                'with_ngram':outputs['with_ngram']['outcomes'][i]}
                               for i,r in enumerate(subset)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:value for key,value in report.items() if key != 'api_cases'},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
