"""Serialize a project filesystem transaction across processes."""
import hashlib
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def project_lock(project):
    # The OS releases this lock if the process dies. Keep the stable lock inode outside the worktree.
    token = hashlib.sha256(os.fsencode(project)).hexdigest()
    directory = Path(tempfile.gettempdir()) / (
        "tsh-closeout-" + str(getattr(os, "getuid", lambda: "user")())
    )
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.is_symlink() or (
        hasattr(os, "getuid") and directory.stat().st_uid != os.getuid()
    ):
        raise ValueError(f"Untrusted temporary lock directory: {directory}")
    with (directory / token).open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            if lock.tell() == 0:
                lock.write(b"0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
