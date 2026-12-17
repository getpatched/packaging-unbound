#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import ctypes
import pathlib
import tempfile

git = ctypes.CDLL("libgit2.so.1.1")
git.git_repository_init.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_char_p, ctypes.c_uint]
git.git_repository_free.argtypes = [ctypes.c_void_p]
git.git_repository_free.restype = None
if git.git_libgit2_init() < 1:
    raise SystemExit("Library initialization failed")
with tempfile.TemporaryDirectory() as directory:
    repo = ctypes.c_void_p()
    if git.git_repository_init(ctypes.byref(repo), directory.encode(), 0) != 0:
        raise SystemExit("Repository initialization failed")
    git.git_repository_free(repo)
    if not (pathlib.Path(directory) / ".git/HEAD").is_file():
        raise SystemExit("Missing HEAD")
git.git_libgit2_shutdown()
PY
