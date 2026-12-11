import ctypes
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
import urllib.parse
import urllib.request
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
import vsp
from lib.downloads import ALLOWED_REDIRECT_HOSTS, RedirectNotAllowed, download


class Response(io.BytesIO):
    def __init__(self, body, status=200, headers=None, interrupted=False):
        super().__init__(body)
        self.status = status
        self.headers = headers or {}
        self.interrupted = interrupted

    def read1(self, size):
        block = super().read(size)
        if not block and self.interrupted:
            raise TimeoutError('connection interrupted')
        return block


class InstallerTests(unittest.TestCase):
    def test_preview_prepares_aligned_stills_without_rendering(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            (project / 'project.json').write_text('{}', encoding='utf-8')
            python = project / 'python'
            python.touch()
            args = SimpleNamespace(project=folder, force=False, skip_aligner=False, times='1.8,2,3.2')
            with patch('vsp.voice_only', return_value=False), patch('vsp.venv_python', return_value=python), \
                 patch('vsp_common.tool_path', return_value='node'), patch('vsp.run') as run:
                self.assertEqual(vsp.build(args, preview=True), 0)
            self.assertEqual([Path(call.args[1]).name for call in run.call_args_list],
                             ['make_voice.py', 'align_words.py', 'make_audio.py', 'stills.mjs'])
            self.assertIn('--check', run.call_args.args)
            self.assertNotIn('--scan', run.call_args.args)
            self.assertEqual(run.call_args.args[-2:], ('--times', '1.8,2,3.2'))

    def test_preview_scan_is_opt_in(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            (project / 'project.json').write_text('{}', encoding='utf-8')
            python = project / 'python'
            python.touch()
            args = SimpleNamespace(project=folder, force=False, skip_aligner=False, times=None, scan=True)
            with patch('vsp.voice_only', return_value=False), patch('vsp.venv_python', return_value=python), \
                 patch('vsp_common.tool_path', return_value='node'), patch('vsp.run') as run:
                self.assertEqual(vsp.build(args, preview=True), 0)
            self.assertIn('--scan', run.call_args.args)
            self.assertIn('--check', run.call_args.args)

    def test_interrupted_download_resumes_on_next_attempt(self):
        full = b'abcdef'
        with tempfile.TemporaryDirectory() as folder, patch('lib.downloads.time.sleep'), patch(
            'lib.downloads.open_url', side_effect=[
                Response(b'abc', headers={'Content-Length': '6'}, interrupted=True),
                Response(b'def', 206, {'Content-Range': 'bytes 3-5/6'}),
            ]
        ) as urlopen:
            target = Path(folder) / 'asset'
            download('https://example.test/asset', target, hashlib.sha256(full).hexdigest())
            self.assertEqual(target.read_bytes(), full)
            self.assertFalse(target.with_suffix('.part').exists())
            self.assertEqual(urlopen.call_args.args[0].get_header('Range'), 'bytes=3-')

    def test_resume_across_runs_when_server_ignores_range(self):
        full = b'abcdef'
        with tempfile.TemporaryDirectory() as folder, patch(
            'lib.downloads.open_url', side_effect=[
                Response(b'abc', headers={'Content-Length': '6'}),
                Response(full, headers={'Content-Length': '6'}),
            ]
        ) as urlopen:
            target = Path(folder) / 'asset'
            digest = hashlib.sha256(full).hexdigest()
            with self.assertRaisesRegex(RuntimeError, 'stopped at byte 3'):
                download('https://example.test/asset', target, digest, attempts=1)
            self.assertFalse(target.exists())
            self.assertEqual(target.with_suffix('.part').read_bytes(), b'abc')
            download('https://example.test/asset', target, digest)
            self.assertEqual(target.read_bytes(), full)
            self.assertEqual(urlopen.call_args.args[0].get_header('Range'), 'bytes=3-')

    def test_unexpected_range_does_not_append(self):
        with tempfile.TemporaryDirectory() as folder, patch(
            'lib.downloads.open_url',
            return_value=Response(b'xyz', 206, {'Content-Range': 'bytes 0-2/6'})
        ):
            target = Path(folder) / 'asset'
            part = target.with_suffix('.part')
            part.write_bytes(b'abc')
            with self.assertRaisesRegex(RuntimeError, 'different byte range'):
                download('https://example.test/asset', target, '0'*64, attempts=1)
            self.assertEqual(part.read_bytes(), b'abc')
            self.assertFalse(target.exists())

    def test_winget_requests_noninteractive_user_scope_and_explains_failure(self):
        windows = SimpleNamespace(shell32=SimpleNamespace(IsUserAnAdmin=lambda: False))
        failure = subprocess.CalledProcessError(1, 'winget')
        with patch.object(ctypes, 'windll', windows, create=True), patch('vsp.system_manager', return_value='winget'), \
             patch('vsp_common.tool_path', return_value=None), patch('vsp.subprocess.run', side_effect=failure) as run:
            with self.assertRaisesRegex(RuntimeError, 'review any agreement or administrator prompt'):
                vsp.check_system(install=True)
        command = run.call_args.args[0]
        self.assertIn('--silent', command)
        self.assertIn('--disable-interactivity', command)
        self.assertEqual(command[-2:], ['--scope', 'user'])
        self.assertNotIn('--accept-package-agreements', command)

    def test_ready_validates_before_linking_and_aborts_on_failure(self):
        opts = SimpleNamespace(voice_only=False, check=False, install_system=False, skip_aligner=False,
            no_chrome=False, with_maps=False, with_puppeteer=False, with_hyperframes=False,
            with_remotion=False, with_blender=False, no_link=False, ready=True)
        for verify_result, smoke_result, expected in [(1, 0, ['verify']), (0, 1, ['verify', 'smoke']),
                                                      (0, 0, ['verify', 'smoke', 'link'])]:
            with self.subTest(verify_result=verify_result, smoke_result=smoke_result), tempfile.TemporaryDirectory() as folder:
                stages = []
                def smoke(args, *, out):
                    self.assertEqual(out.parent, Path(folder))
                    self.assertEqual(list(out.iterdir()), [])
                    stages.append('smoke')
                    return smoke_result
                with patch.object(vsp, 'STATE', Path(folder)), patch('vsp.os_key', return_value='win64'), \
                     patch('vsp.check_system', return_value=True), patch('vsp.bootstrap_uv', return_value='uv'), \
                     patch('vsp.create_venv'), patch('vsp.run'), patch('vsp.download') as asset, patch('vsp.install_chrome'), \
                     patch('vsp.verify', side_effect=lambda _: stages.append('verify') or verify_result), \
                     patch('vsp.smoke', side_effect=smoke), patch('vsp.link_skills', side_effect=lambda _: stages.append('link')):
                    self.assertEqual(vsp.install(opts), max(verify_result, smoke_result))
                self.assertIn(vsp.MMS_URL, [call.args[0] for call in asset.call_args_list])
                self.assertEqual(stages, expected)

    def test_checksum_mismatch_fails_without_retry(self):
        full = b'abcdef'
        with tempfile.TemporaryDirectory() as folder, patch('lib.downloads.time.sleep') as sleep, patch(
            'lib.downloads.open_url', return_value=Response(full, headers={'Content-Length': '6'})
        ) as opened:
            target = Path(folder) / 'asset'
            with self.assertRaisesRegex(RuntimeError, 'SHA256 mismatch'):
                download('https://example.test/asset', target, '0' * 64)
            self.assertEqual(opened.call_count, 1)
            sleep.assert_not_called()
            self.assertFalse((target.parent / 'asset.lock').exists())

    def test_windows_lock_writes_a_byte_and_retries(self):
        full = b'abcdef'
        sizes = []

        fake = SimpleNamespace(LK_NBLCK=1, LK_LOCK=0, LK_UNLCK=0)

        def locking(fd, mode, length):
            if mode != fake.LK_NBLCK:
                return
            sizes.append((os.fstat(fd).st_size, mode, length))
            if len(sizes) == 1:
                raise OSError('busy')

        fake.locking = locking
        with tempfile.TemporaryDirectory() as folder, patch('lib.downloads.time.sleep') as sleep, patch(
            'lib.downloads.open_url', return_value=Response(full, headers={'Content-Length': '6'})
        ), patch('lib.downloads._windows', return_value=True), patch.dict(sys.modules, {'msvcrt': fake}):
            target = Path(folder) / 'asset'
            download('https://example.test/asset', target, hashlib.sha256(full).hexdigest())
            self.assertEqual(target.read_bytes(), full)
            self.assertFalse((target.parent / 'asset.lock').exists())
        self.assertEqual(sizes, [(1, fake.LK_NBLCK, 1), (1, fake.LK_NBLCK, 1)])
        sleep.assert_called_once()

    def test_open_url_passes_timeout_as_keyword(self):
        request = urllib.request.Request('https://example.test/asset')
        opener = unittest.mock.Mock()
        with patch('lib.downloads.urllib.request.build_opener', return_value=opener):
            from lib.downloads import open_url
            open_url(request, 60)
        opener.open.assert_called_once_with(request, timeout=60)

    def test_redirects_stay_on_pinned_hosts(self):
        from lib.downloads import AllowedRedirectHandler
        handler = AllowedRedirectHandler()
        request = urllib.request.Request('https://github.com/example/file')
        allowed = handler.redirect_request(
            request, None, 302, 'Found', {}, 'https://release-assets.githubusercontent.com/asset')
        self.assertEqual(urllib.parse.urlparse(allowed.full_url).hostname, 'release-assets.githubusercontent.com')
        for host in ('objects.githubusercontent.com', 'storage.googleapis.com', 'dl.fbaipublicfiles.com',
                     'raw.githubusercontent.com', 'github.com'):
            self.assertIn(host, ALLOWED_REDIRECT_HOSTS)
        with self.assertRaises(RedirectNotAllowed):
            handler.redirect_request(request, None, 302, 'Found', {}, 'https://evil.example/asset')
