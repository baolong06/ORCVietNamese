"""Retry bounded teacher-cache generation, preserving all successful train contexts."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();builder=Path(__file__).resolve().parents[1]/'build_llm_training_context.py'
    attempt=0
    while not (args.output/'metadata.json').exists():
        attempt+=1
        result=subprocess.run([sys.executable,str(builder),'--data',str(args.data),'--output',str(args.output),'--wait-quota'])
        (args.output/'builder_status.json').write_text(json.dumps({'attempt':attempt,'last_exit_code':result.returncode,
            'updated_unix':time.time(),'complete':(args.output/'metadata.json').exists()}))
        if result.returncode:time.sleep(60)


if __name__=='__main__':main()
