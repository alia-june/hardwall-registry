"""Local pre-import integrity guard, not independent trust or a sandbox."""
import hashlib
import json
import os
import pathlib
import stat

BASE_DIRECTORY = pathlib.Path(__file__).resolve().parent
MANIFEST_SHA256 = "c3abda7c47d15446d94a4fc706da7b96604f792204f507e6a289ed6fd9518fa0"

class Refused(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise Refused(message)

def bounded_read(filename, ceiling):
    # Trusted stable parent directory required; no claim of hostile concurrency safety.
    require(hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'O_NONBLOCK'), 'platform not qualified')
    descriptor = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_size <= ceiling, 'file type or ceiling')
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            payload = stream.read(ceiling + 1)
        after = os.fstat(descriptor)
        require(len(payload) == before.st_size and (before.st_size, before.st_mtime_ns, before.st_ctime_ns) == (after.st_size, after.st_mtime_ns, after.st_ctime_ns), 'file changed')
        return payload
    finally:
        os.close(descriptor)

def verify_baseline(directory=BASE_DIRECTORY):
    raw = bounded_read(directory / 'BASELINE.json', 65536)
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, 'manifest pin mismatch')
    manifest = json.loads(raw)
    prior = directory / 'prior'
    require(prior.is_dir() and not prior.is_symlink(), 'baseline root')
    observed = set()
    for folder, directories, filenames in os.walk(prior, followlinks=False):
        for name in directories:
            require(not (pathlib.Path(folder) / name).is_symlink() and name != '__pycache__', 'unexpected directory')
        for name in filenames:
            member = pathlib.Path(folder) / name
            relative = member.relative_to(prior).as_posix()
            require(relative in manifest and len(observed) < 28, 'unexpected member')
            require(hashlib.sha256(bounded_read(member, 2097152)).hexdigest() == manifest[relative], 'baseline member digest')
            observed.add(relative)
    require(observed == set(manifest) and len(observed) == 28, 'baseline inventory')
    return MANIFEST_SHA256
