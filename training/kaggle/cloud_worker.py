"""One GPU slot: train/checkpoint a model and evaluate only after training completes."""
import json
from pathlib import Path
import subprocess
import sys


def main():
    arguments=sys.argv[1:]
    source=Path(__file__).resolve().parent
    code=subprocess.call([sys.executable,str(source/'train_full_corpus.py'),*arguments])
    if code:return code
    run=Path(arguments[arguments.index('--output')+1]);data=Path(arguments[arguments.index('--data')+1])
    output=run/'test_results.json'
    if not output.exists():
        subprocess.run([sys.executable,str(source/'eval_full_corpus.py'),'--run',str(run),'--data',str(data),'--output',str(output)],check=True)
    result=json.loads((run/'result.json').read_text());test=json.loads(output.read_text())
    selected=json.loads((run/'best_metrics.json').read_text())
    result.update(test_by_kind=test['metrics'],test_macro_cer=test['macro_cer'],official_test_evaluated=True,
                  test_provenance=test['provenance'],selected_epoch=selected['epoch'])
    (run/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return 0


if __name__=='__main__':sys.exit(main())
