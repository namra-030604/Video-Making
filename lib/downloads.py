"""Resumable, checksum-pinned downloads for installer assets."""
import hashlib
import http.client
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

CONTENT_RANGE = re.compile(r'bytes (\d+)-(\d+)/(\d+)')
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}
CHUNK = 256 * 1024


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def transfer(url, partial):
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {'Accept-Encoding': 'identity'}
    if offset:
        headers['Range'] = 'bytes=%d-' % offset
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status == 206:
            match = CONTENT_RANGE.fullmatch(response.headers.get('Content-Range', ''))
            if not match:
                raise OSError('Missing or invalid Content-Range')
            start, last, total = map(int, match.groups())
            if start != offset or not start <= last < total:
                raise OSError('Server returned a different byte range')
            response_end = last + 1
        else:
            # A server may ignore Range and send the entire file.
            offset = 0
            length = response.headers.get('Content-Length')
            total = response_end = int(length) if length is not None else None
        read = getattr(response, 'read1', response.read)
        with partial.open('ab' if offset else 'wb') as out:
            position = offset
            for block in iter(lambda: read(CHUNK), b''):
                if response_end is not None and position + len(block) > response_end:
                    raise OSError('Response exceeded its advertised byte range')
                out.write(block)
                position += len(block)
    if total is not None and position != total:
        raise OSError('Asset transfer stopped at byte %d of %d' % (position, total))


def download(url, dest, expected, *, attempts=4):
    if attempts < 1:
        raise ValueError('Download attempts must be positive')
    dest = Path(dest)
    if dest.is_file() and sha256(dest) == expected:
        print('  cached:', dest.name)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Keep the lock file so concurrent processes always lock the same inode.
    with dest.with_name(dest.name + '.lock').open('a+b') as lock:
        lock.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError('Could not lock %s. If another installer is running, wait for it to finish.'
                               % dest.name) from error
        return _download_locked(url, dest, expected, attempts)


def _download_locked(url, dest, expected, attempts):
    if dest.is_file() and sha256(dest) == expected:
        print('  cached:', dest.name)
        return dest
    partial = dest.with_name(dest.name + '.part')
    for attempt in range(attempts):
        try:
            # A completed transfer may have been interrupted before publication.
            if not (partial.is_file() and attempt == 0 and sha256(partial) == expected):
                transfer(url, partial)
                if sha256(partial) != expected:
                    partial.unlink()
                    raise OSError('SHA256 mismatch')
            partial.replace(dest)
        except urllib.error.HTTPError as error:
            if error.code == 416 and partial.is_file():
                partial.unlink()
            elif error.code not in TRANSIENT_HTTP:
                raise RuntimeError('Download failed for %s: HTTP %s' % (dest.name, error.code)) from error
            failure = error
        except (OSError, http.client.HTTPException) as error:
            failure = error
        else:
            print('  downloaded and verified:', dest.name)
            return dest
        if attempt + 1 < attempts:
            print('  retrying %s after %s' % (dest.name, failure), flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError('Download failed for %s after %d attempts: %s. Rerun install to retry.'
                       % (dest.name, attempts, failure)) from failure
