# Agent install guide

## Install and verify readiness

Run the OS-specific quick start in the [README](README.md). Use a full checkout, since the skill router depends on scripts and assets outside its own directory. The PowerShell and shell wrappers accept the same options.

| Task | CLI |
| --- | --- |
| Inspect prerequisites without installing | `python vsp.py install --check` |
| Install dependencies, verify, render a fresh full-video sample, and link the skill | `python vsp.py install --ready` |
| Install missing system tools as part of setup | Add `--install-system` |
| Install and verify without linking into an agent | Add `--no-link` |
| Link a verified checkout to a custom skill directory | `python vsp.py link-skills --skills-dir DIR` |

Use `py -3` in PowerShell or `python3` on POSIX if `python` is unavailable. The installer creates `.venv`, using the pinned dependencies from the full-video or voice-only lockfile when uv is available. A plain `install` completes dependency setup. Use `--ready` when preparing a new skill installation for use.

## Recover from setup failures

- **Interrupted download.** Rerun the same command. Verified assets are reused, and partial assets are resumed when supported. A checksum mismatch forces a fresh transfer.
- **WinGet needs interaction.** The automatic step uses silent, noninteractive mode and requests user scope from an unelevated session. If a tool requires an agreement or administrator approval, run the manual command shown in the error, reopen PowerShell, and rerun setup.
- **Codex sees the skill but cannot find the pack.** Run setup from the full clone. Keep the clone in place after linking. If a previously managed skill points to another clone, run `link-skills --relink` from the verified checkout.
- **Bootstrap Python or uv is unavailable.** Install uv with `brew install uv` on macOS or `winget install --id astral-sh.uv -e` on Windows. On Linux with Python and pip, use `python3 -m pip install --user uv==0.13.7`.
- **The local browser cannot reach loopback.** Set `VSP_NO_SERVER=1` for a file-based run. Projects using pack-served assets or fonts must load them from local paths for this mode.

The cache is `VSP_CACHE` or `${XDG_CACHE_HOME:-~/.cache}/video-skill-pack`. The installer writes `.vsp-state/python` to locate the project interpreter. Windows copies the skill by default.

## Supported systems

Linux x86_64, **macOS 14 or newer**, and Windows 10/11 x64 are supported. Full video on macOS requires Apple Silicon. Intel Macs, including x86_64 Python under Rosetta, automatically use voice-only mode with onnxruntime 1.23.2; `--voice-only` or `VSP_VOICE_ONLY=1` forces that tier anywhere. Full video requires Node 18+ and ffmpeg/ffprobe with libx264; voice-only needs ffmpeg for mixing. Python 3.8+ or uv starts the installer; uv creates runtime Python 3.13 (3.12-3.13 supported).

## Verify and work

`install --ready` verifies the installed tier and, for full video, renders a fresh sample before linking the skill. It prints one of **Full video ready**, **Voice-only ready**, or **Video ready without caption alignment**.

```text
python3 vsp.py install --ready
python3 vsp.py preview my-video
python3 vsp.py preview my-video --times 1.8,2,3.2
python3 vsp.py preview my-video --scan
python3 vsp.py new my-video
python3 vsp.py build my-video
```
On Windows PowerShell, replace `python3` with `py -3`.

`preview <project>` runs voice, alignment, audio, and review stills with a determinism check. It does not scan the whole duration or render the video. Add `--scan` to sample for blank or static frames, and `--times` for exact cue times. `verify` exercises the installed tier; full video checks packages, ffmpeg, ffprobe, models, Chrome rendering, routing and links. `smoke` runs the seven stages with restart markers under `smoke-test/out/`, then requires `qc_final.json` to say `pass: true`. `smoke --clean` restarts. `build <dir> --force` rebuilds stages. `new <dir> --motion --vertical` scaffolds a vertical motion-studio project. Use `python vsp.py uninstall-notes` to list installed paths; it removes nothing.

Set `VSP_FFMPEG`, `VSP_FFPROBE`, `VSP_NODE`, `VSP_BLENDER` or `CHROME` for nonstandard executable locations. The finder also checks PATH and common Homebrew, WinGet, Chocolatey, ffmpeg and Blender directories. `--with-blender` checks the optional Blender executable. `--with-maps`, `--with-puppeteer`, `--with-hyperframes` and `--with-remotion` install optional npm packages.

MMS_FA model weights are **CC-BY-NC 4.0 (non-commercial)**. Do not use that model for commercial captions. The first install downloads about 1.26 GB for MMS_FA unless `--skip-aligner` is selected. Run one heavy stage at a time and report unverified outputs honestly.

## Voice-only commands

On Intel Macs, `install` selects voice-only automatically and does not download Torch, MMS_FA, or Chrome. On any OS, force the tier with `python3 vsp.py install --voice-only` (Windows: `py -3 vsp.py install --voice-only`). Run `python3 vsp.py new my-video`, edit `project.json`, then `python3 vsp.py voice my-video` and `python3 vsp.py audio my-video`. `scripts/make_voice.py` and the audio mix scripts remain available. `build`, `smoke`, direct stills/render and subtitle QC exit with one friendly message because the pinned stack does not support Intel Mac video rendering. `verify` checks the voice tier without requiring Node, Torch or Chrome.
