"""Recover checkpoint files whether Kaggle exposes individual outputs or one ZIP."""
from pathlib import Path,PurePosixPath
import shutil
import zipfile


def recover_output(output):
    output=Path(output)
    archives=list(output.glob('_output_*.zip'))+list(output.glob('recovered-kaggle-output.zip'))
    for archive in archives:
        if not zipfile.is_zipfile(archive):continue
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                relative=PurePosixPath(item.filename)
                if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe Kaggle output path')
                keep=(relative.name in ('state.zip','session_result.json','parallel_status.json','cloud_protocol.json')
                      or relative.suffix=='.log' or 'source' in relative.parts and relative.suffix=='.py'
                      or 'runs' in relative.parts and relative.suffix=='.json')
                if not keep or item.is_dir():continue
                target=output/Path(*relative.parts)
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as source,target.open('wb') as destination:shutil.copyfileobj(source,destination)
    if not (output/'state.zip').exists():
        matches=list(output.rglob('state.zip'))
        if len(matches)==1 and matches[0]!=output/'state.zip':shutil.copyfile(matches[0],output/'state.zip')
    for name in ('session_result.json','parallel_status.json'):
        if not (output/name).exists():
            matches=list(output.rglob(name))
            if len(matches)==1:shutil.copyfile(matches[0],output/name)
    checkpoint=output/'state.zip'
    if checkpoint.exists():
        with zipfile.ZipFile(checkpoint) as z:
            for item in z.infolist():
                relative=PurePosixPath(item.filename)
                if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe checkpoint path')
                if '_frozen_source' in relative.parts and relative.suffix=='.py':
                    target=output/'source'/relative.name;target.parent.mkdir(exist_ok=True)
                    target.write_bytes(z.read(item))
    return checkpoint.exists()
