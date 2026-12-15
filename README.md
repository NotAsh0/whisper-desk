# Whisper Desk for Android

This branch contains the Android client. For the desktop application switch to the windows branch.

## Install and use

Use the arm64-v8a debug APK for a 64-bit ARM phone running Android 9 or later. The x86_64 APK is for compatible emulators. These are personal test builds. Only install a build you trust. Use a release signing key before distributing.

1. Open Whisper Desk and select local audio or video with the Android file picker. For YouTube, paste a single HTTPS video link you have permission to download. No account, playlist or live support.
2. Choose a model and tap Transcribe. Small is selected by default. Try Tiny or Base for lower memory use. Keep the app open. Cancel stops the job and leaves the previous transcript intact. Native loading and network operations can take a moment to stop.
3. Edit the result and choose Export. Save to a local folder. TXT and Markdown allow arbitrary edits. Keep one logical line per timed cue for SRT and JSON. A blank line omits that cue. Wrapped text is fine. Edits do not retime speech.
4. Export before leaving. There is no transcript history or background service. Backups are disabled. Android can discard an activity under memory pressure.

## Storage and privacy

The app uses four CPU threads and multilingual whisper.cpp with greedy decoding and automatic language detection. Q5 model files differ from CTranslate2 INT8 on Windows. The first use downloads the chosen model from the ggerganov/whisper.cpp repository on Hugging Face, verifies SHA-256 and saves it in private no-backup storage. Future local runs need no network. Clear app storage to remove all cached models.

| Model | Parameters | Download |
| --- | ---: | ---: |
| Tiny | 39M | 32 MB |
| Base | 74M | 60 MB |
| Small | 244M | 190 MB |
| Medium | 769M | 539 MB |

Model downloads and YouTube require internet. No analytics, paid APIs or cloud speech processing. YouTube receives requested links. The app asks only for internet permission. Choose local files and a local keyboard for sensitive material. Debug builds are accessible to authorized debugging tools.

Allow room for extracted libraries, a temporary media copy and 16 kHz mono float audio (about 230 MB per hour). Temporary files are removed at job end. An interrupted process can leave cache files. Split long recordings if storage or memory is tight. Performance, battery and heat depend on the phone. Check numbers, names, timestamps and unfamiliar terms before relying on the text.

## Build

Clone with submodules or run `git submodule update --init --recursive` on this branch. Install JDK 21, Android SDK platform 36, Build Tools 36, NDK 28.2.13676358 and CMake 3.22.1. Set JAVA_HOME and ANDROID_HOME. Run `gradlew.bat assembleDebug` on Windows. APKs appear under build/outputs/apk/debug. The ARM64 and x86_64 builds are separate.

## Smoke test

Use an original short spoken WAV with a reference sentence. Confirm that an empty source prompts for a file. Select Tiny, transcribe, compare the result and detected language, and repeat in airplane mode. Edit a line, save each format and check filenames, Unicode text and cue timing. Start another run, cancel, and confirm the previous edits remain. Check that a failed download allows retry. Repeat with Small. Verify links only with permitted material.

## Dependencies

- [Whisper](https://github.com/openai/whisper) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp), pinned in the Git submodule.
- [Quantized Whisper models](https://huggingface.co/ggerganov/whisper.cpp).
- [youtubedl-android](https://github.com/yausername/youtubedl-android) packages yt-dlp and FFmpeg. Extractor changes can break YouTube downloads. Review bundled dependency licenses before redistribution.
