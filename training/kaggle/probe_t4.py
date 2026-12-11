"""Private Kaggle T4 environment probe; contains no API credential."""
import json
from pathlib import Path
import subprocess
import sys

root=Path('/kaggle/working')
info={'python':sys.version,'gpu_query':subprocess.run(['nvidia-smi','--query-gpu=name,memory.total,driver_version',
    '--format=csv,noheader'],capture_output=True,text=True).stdout}
(root/'probe.json').write_text(json.dumps(info,indent=2))
print(json.dumps(info),flush=True)
subprocess.run([sys.executable,'-m','pip','install','--quiet','paddlepaddle-gpu==3.2.2',
                '-i','https://www.paddlepaddle.org.cn/packages/stable/cu126/'],check=True)
import paddle
info.update(paddle=paddle.__version__,devices=paddle.device.cuda.device_count(),cuda=paddle.is_compiled_with_cuda())
assert info['devices']>=2 and info['cuda'], 'Two CUDA devices required for independent parallel training'
info['tests']=[]
for i in range(2):
    paddle.set_device(f'gpu:{i}')
    info['tests'].append({'device':i,'name':paddle.device.cuda.get_device_name(i),
                          'matmul':float((paddle.ones([4,4])@paddle.ones([4,4])).sum())})
(root/'probe.json').write_text(json.dumps(info,indent=2))
print('T4_PROBE_SUCCESS '+json.dumps(info),flush=True)
