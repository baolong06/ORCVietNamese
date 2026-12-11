"""Publish complete training artifacts despite transient Windows reader locks."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time


def replace_file(source, target, attempts=20):
    """Retry sharing/access violations; leave the source intact on permanent failure."""
    for attempt in range(attempts):
        try:
            os.replace(source, target)
            return
        except OSError as exc:
            retryable = isinstance(exc, PermissionError) or getattr(exc, 'winerror', None) in (5, 32, 33)
            if not retryable or attempt + 1 == attempts:
                raise
            time.sleep(min(.02 * 2 ** attempt, .25))


def atomic_json(path, value):
    path = Path(path)
    # Unique temporary paths avoid collisions between independent status writers.
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix=path.name + '.', suffix='.pending', delete=False) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
        temporary = Path(stream.name)
    replace_file(temporary, path)


def publish_status(path, value):
    """A telemetry write must not terminate an otherwise healthy GPU trainer."""
    try:
        atomic_json(path, value)
        return True
    except OSError as exc:
        print(f'STATUS_WRITE_WARNING {Path(path).name}: {type(exc).__name__}', file=sys.stderr, flush=True)
        return False


def read_json(path):
    for attempt in range(8):
        try:
            return json.loads(Path(path).read_text(encoding='utf-8'))
        except PermissionError:
            if attempt < 7:
                time.sleep(.02 * (attempt + 1))
        except (OSError, ValueError):
            return {}
    return {}
