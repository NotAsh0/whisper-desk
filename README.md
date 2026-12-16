# Whisper Desk

Whisper Desk transcribes audio and video on your device. Choose a Whisper model, edit the transcript alongside its timestamps, then export TXT, Markdown, SRT or JSON. The desktop app runs on Windows 11. For Android 9 or newer, see the [Android build and setup guide](https://github.com/NotAsh0/whisper-desk/tree/android).

## Run on Windows

1. Install [64-bit Python 3.12](https://www.python.org/downloads/windows/) with Tcl/Tk and the Windows `py` launcher.
2. Clone the Windows branch, or download and extract the source from the [Windows branch](https://github.com/NotAsh0/whisper-desk/tree/windows).

   ```powershell
   git clone --branch windows https://github.com/NotAsh0/whisper-desk.git
   cd whisper-desk
   ```

3. Double-click **Whisper Desk.cmd**. On first launch it creates a Python environment under `%LOCALAPPDATA%\WhisperDesk\venv` and installs the required packages, including FFmpeg through imageio-ffmpeg. For optional YouTube input, install a current [Node.js](https://nodejs.org/) or [Deno](https://deno.com/) and put it on your PATH.

### Pin Whisper Desk to the taskbar

From the Windows source folder, run this once in PowerShell to create or update the **Whisper Desk** shortcut in your Start menu.

```powershell
& '.\Whisper Desk.cmd' --shortcut
```

Search for **Whisper Desk** in Start, right-click the result and choose **Pin to taskbar**. Use the **More** menu if needed. The shortcut uses the app icon and opens the source folder where you ran setup. Each source folder has a separate Windows taskbar identity, so a pin opens the intended copy even if another copy is running. If you move the app folder or replace an older pin, unpin the old entry, run setup again and pin the updated shortcut.

## Transcribe and export

1. Browse for an audio or video file (Ctrl+O), or paste a single HTTPS YouTube link for a recorded video you have permission to download.
2. Choose Tiny, Base, Small (the default) or Medium, then press **Transcribe** (Ctrl+Enter). The first run for each model downloads missing model files from Hugging Face. Transcribing local recordings works offline once the selected model is cached.
3. Press Esc to cancel. A cancelled or failed run leaves the previous transcript available.
4. Edit the text beside the timestamps. For SRT and JSON, keep one logical line per cue. A blank line omits its cue. Text wraps visually and edits leave the cue times in place.
5. Choose a format and press **Export** (Ctrl+S). The app writes UTF-8. JSON includes language, model, duration and segment times in seconds. Export before closing because edits stay in memory.

## Storage and privacy

Models use `%LOCALAPPDATA%\WhisperDesk\models` by default. If `D:\Whisper Models` already exists, the app keeps using that directory. To choose a different cache, set the user environment variable `WHISPER_DESK_MODEL_DIR` to an absolute path and relaunch. Keep recordings and exports outside your source checkout.

Faster-Whisper runs CTranslate2 on eight CPU threads in INT8 mode with automatic language detection. Speech recognition runs locally without an account or paid API. The app connects to the network to install packages, download uncached models and fetch requested YouTube videos. Downloaded audio is temporary. A crash or locked file can leave temporary data behind.

The app processes the first audio track and holds decoded audio in memory. Split very long recordings. Review names, numbers, timing and language before relying on a transcript. Speaker labels, playlists, live streams and sign-in are unsupported. YouTube extraction can change or fail. Local files remain usable offline.

## Develop and verify

Run the launcher once, then run the following from PowerShell. The sample script creates synthetic speech using the system voice and writes it to the app data directory. Use an English system voice.

```powershell
powershell.exe -NoProfile -File .\sample.ps1
$python = "$env:LOCALAPPDATA\WhisperDesk\venv\Scripts\python.exe"
& $python -m unittest
& $python verify.py
& $python benchmark.py
```

The unit tests use a loopback MP4 with simulated YouTube metadata. The GUI check exercises cancellation, Small-model transcription, edits and all four exports. Live YouTube extraction has yet to be verified. If you [report a bug](https://github.com/NotAsh0/whisper-desk/issues), include your OS, the input format, the model and steps to reproduce. Use a synthetic sample in public reports.

<details>
<summary>Example benchmark on Windows 11</summary>

Median over three runs on a Core Ultra 9 285H using 14.48 seconds of synthetic English speech. The measurements exclude FFmpeg and model loading.

| Model | Median inference | Word errors |
| --- | ---: | ---: |
| Tiny | 0.50 s | 0/43 |
| Base | 0.87 s | 0/43 |
| Small | 2.51 s | 0/43 |

This sample measures speed on one machine. Real-world accuracy and timing vary.

</details>

## License

Whisper Desk source is available under the [MIT License](LICENSE). The packages and model files fetched during setup retain their own terms. See [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [Whisper](https://github.com/openai/whisper), [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg), [FFmpeg](https://ffmpeg.org/legal.html), [yt-dlp](https://github.com/yt-dlp/yt-dlp#license) and [yt-dlp EJS](https://github.com/yt-dlp/ejs).
