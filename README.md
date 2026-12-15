# Whisper Desk

Double-click **Whisper Desk.cmd**. This PC is set up. On a new Windows 11 PC install 64-bit Python 3.12 with Tcl/Tk and the Windows py launcher, ensure D: is writable, then run the same launcher. For YouTube use a current Node.js or Deno on PATH. The launcher installs Python dependencies including FFmpeg via imageio-ffmpeg into %LOCALAPPDATA%\WhisperDesk\venv. Keep the app files together. To repair a damaged environment, run the environment's python.exe with `-m pip install --force-reinstall -r requirements.txt` from this folder.

## Transcribe

1. Browse for audio or video (Ctrl+O), or choose YouTube and paste an HTTPS link to one recorded video you have permission to download.
2. Choose Tiny, Base, Small (default) or Medium. Press Transcribe (Ctrl+Enter). The first use downloads missing model files from Hugging Face to **D:\Whisper Models**. A partial file is replaced on retry. A cached model works offline with local recordings.
3. Watch the stage and estimated progress. Esc cancels. An unsuccessful run leaves the prior transcript available.
4. Edit the text beside the timestamps. Lines wrap automatically. Preserve one logical line per segment for timed exports. Leave a line blank to omit its cue. Changing line order also changes which text belongs to each timestamp.
5. Select txt, md, srt or json and Export (Ctrl+S). Choose a local, non-synced folder. All use UTF-8. JSON includes language, model, duration and segment times in seconds. Nothing auto-saves.

## Privacy and limits

Faster-Whisper runs CTranslate2 on eight CPU threads in INT8 mode with automatic language detection, voice activity detection and beam size 5. No GPU, paid API, telemetry or cloud transcription. Package installation, uncached model downloads and YouTube access require networking. YouTube receives the requested link and ordinary connection information. Downloaded audio uses a temporary directory removed on job completion or cancellation. A crash or locked file can leave temporary data behind.

One recording and the first audio track at a time. Audio is decoded into memory, so split very long recordings. Progress follows emitted segments and can jump over silence. Review names, numbers, timing and language, especially for short, noisy or multilingual recordings. No speaker labels. YouTube availability depends on the extractor, region and site restrictions. No login, playlist or live support. If extraction fails, try a permitted local copy. If a cached model is damaged, close the app and rename its subfolder before trying again.

## Local benchmark

Core Ultra 9 285H, Windows 11. Median wall time for three transcriptions of 14.48 seconds of synthetic English speech after loading each model, excluding FFmpeg and model load. Word error compares the final output to 43 reference words, ignoring case and punctuation and treating 9 as nine.

| Model | Median seconds | Word errors |
| --- | ---: | ---: |
| Tiny | 0.50 | 0/43 |
| Base | 0.87 | 0/43 |
| Small | 2.51 | 0/43 |

Tiny was fastest on this sample. One clean voice cannot rank accuracy on real material. Medium is available on demand and was not benchmarked.

## Reproduce from PowerShell

Run the launcher first. The sample script uses Windows speech synthesis and replaces the test sample under the local app data folder. Use an English system voice.

```powershell
powershell.exe -NoProfile -File .\sample.ps1
$python = "$env:LOCALAPPDATA\WhisperDesk\venv\Scripts\python.exe"
& $python -m unittest
& $python verify.py
& $python benchmark.py
```

The tests use a loopback MP4 with simulated YouTube metadata and real yt-dlp download, plus a real GUI transcription with file dialogs substituted. Test exports go to %LOCALAPPDATA%\WhisperDesk. If Pillow is installed the GUI test also saves window screenshots there. Live YouTube extraction has not been verified.
