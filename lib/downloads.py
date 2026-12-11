"""Resumable, checksum-pinned downloads for installer assets."""
import hashlib
import http.client
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

CONTENT_RANGE = re.compile(r'bytes (\d+)-(\d+)/(\d+)')
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}
CHUNK = 256 * 1024
# Another installer may be fetching a large model. Wait, then give up.
LOCK_RETRIES = 180
LOCK_PAUSE = 5
# Pinned asset URLs, plus hosts those URLs actually redirect to.
# GitHub release downloads currently redirect to release-assets.githubusercontent.com.
# objects.githubusercontent.com is the older release-asset host.
ALLOWED_REDIRECT_HOSTS = frozenset({
    'dl.fbaipublicfiles.com',
    'github.com',
    'raw.githubusercontent.com',
    'objects.githubusercontent.com',
    'release-assets.githubusercontent.com',
    'storage.googleapis.com',
})


class RedirectNotAllowed(Exception):
    """A download tried to follow a redirect outside the pinned hosts."""


class AllowedRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = (urllib.parse.urlparse(newurl).hostname or '').lower()
        if host not in ALLOWED_REDIRECT_HOSTS:
            raise RedirectNotAllowed('Redirect host %s is not allowed' % (host or newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_url(request, timeout):
    # The second positional argument is the request body, not the timeout.
    return urllib.request.build_opener(AllowedRedirectHandler).open(request, timeout=timeout)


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
    with open_url(request, timeout=60) as response:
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


def _windows():
    return os.name == 'nt'


def _acquire_lock(lock, name):
    """Lock the download. Windows needs one real byte before msvcrt.locking."""
    if _windows():
        import msvcrt
        last = None
        for attempt in range(LOCK_RETRIES):
            # msvcrt.locking rejects a range past EOF, so the file must contain the byte.
            lock.seek(0)
            lock.write(b'\0')
            lock.truncate()
            lock.flush()
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                return
            except OSError as error:
                last = error
            if attempt + 1 < LOCK_RETRIES:
                time.sleep(LOCK_PAUSE)
        raise RuntimeError('Could not lock %s. If another installer is running, wait for it to finish.'
                           % name) from last
    import fcntl
    # Block until the other installer releases the lock, instead of failing at once.
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)


def _release_lock(lock):
    """Drop a Windows byte lock before the handle closes, so the file can be deleted."""
    if not _windows():
        return
    import msvcrt
    try:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError:
        pass


def download(url, dest, expected, *, attempts=4):
    if attempts < 1:
        raise ValueError('Download attempts must be positive')
    dest = Path(dest)
    if dest.is_file() and sha256(dest) == expected:
        print('  cached:', dest.name)
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    lock_path = dest.with_name(dest.name + '.lock')
    lock_path.touch(exist_ok=True)
    # r+b so a seek(0) write replaces the first byte. Append mode ignores seek on Linux.
    acquired = False
    try:
        with lock_path.open('r+b') as lock:
            _acquire_lock(lock, dest.name)
            acquired = True
            try:
                return _download_locked(url, dest, expected, attempts)
            finally:
                _release_lock(lock)
    finally:
        # Close the handle before unlinking. Windows refuses to delete an open file.
        if acquired:
            lock_path.unlink(missing_ok=True)


def _download_locked(url, dest, expected, attempts):
    if dest.is_file() and sha256(dest) == expected:
        print('  cached:', dest.name)
        return dest
    partial = dest.with_name(dest.name + '.part')
    failure = None
    for attempt in range(attempts):
        try:
            # A completed transfer may have been interrupted before publication.
            if not (partial.is_file() and attempt == 0 and sha256(partial) == expected):
                transfer(url, partial)
                if sha256(partial) != expected:
                    partial.unlink(missing_ok=True)
                    raise RuntimeError('SHA256 mismatch')
            partial.replace(dest)
        except urllib.error.HTTPError as error:
            if error.code == 416 and partial.is_file():
                partial.unlink(missing_ok=True)
            if error.code not in TRANSIENT_HTTP:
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
