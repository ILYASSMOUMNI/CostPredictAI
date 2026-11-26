from contextlib import contextmanager
from pathlib import Path
import tempfile


@contextmanager
def atomic_path(destination):
    """Publish a complete file with a same-directory atomic replacement."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        pending = Path(handle.name)
    try:
        yield pending
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
