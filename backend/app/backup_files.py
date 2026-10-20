"""Prepare attachment replacement before committing a restored database."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
from functools import wraps
from threading import RLock

storage_lock = RLock()


def synchronized_storage(function):
    @wraps(function)
    def protected(*args, **kwargs):
        with storage_lock:
            return function(*args, **kwargs)
    return protected


@contextmanager
def prepared_attachments(directory: Path, contents: dict[str, bytes]):
    staging = Path(tempfile.mkdtemp(prefix='.restore-', dir=directory.parent))
    incoming = staging / 'incoming'
    previous = staging / 'previous'
    incoming.mkdir()
    swapped = False
    preserved = False
    committed = False
    try:
        for name, content in contents.items():
            (incoming / name).write_bytes(content)
        directory.rename(previous)
        preserved = True
        incoming.rename(directory)
        swapped = True
        yield
        committed = True
    except Exception:
        if swapped:
            directory.rename(incoming)
        if preserved:
            previous.rename(directory)
        raise
    finally:
        # Keep the recovery copy if restoring the previous directory failed.
        if not previous.exists() or committed:
            shutil.rmtree(staging, ignore_errors=True)
