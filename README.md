# Whisper Desk for Android

Transcribe audio and video on your Android device, edit the result and export TXT, Markdown, SRT or JSON. Android 9 (API 28) or later is required. For the desktop app, see the [Windows setup guide](https://github.com/NotAsh0/whisper-desk/tree/windows).

## Build and install for testing

Install a JDK (JDK 21 works), [Android SDK](https://developer.android.com/studio) Platform 36, Build Tools 36.0.0, Platform Tools, NDK 28.2.13676358 and CMake 3.22.1. Set `JAVA_HOME` and `ANDROID_HOME` to the JDK and SDK locations. Enable USB debugging to install on a phone with `adb`.

```powershell
git clone --branch android --recurse-submodules https://github.com/NotAsh0/whisper-desk.git
cd whisper-desk
.\gradlew.bat assembleDebug
```

On macOS or Linux use `./gradlew assembleDebug`. If you already cloned the branch, run `git submodule update --init --recursive` before building. The wrapper downloads Gradle and verifies its checksum.

Find the APKs in `build/outputs/apk/debug`. Install the `arm64-v8a` build on a 64-bit ARM phone or the `x86_64` build on a compatible emulator. For example, with one ARM64 phone connected:

```powershell
adb install .\build\outputs\apk\debug\WhisperDesk-arm64-v8a-debug.apk
```

GitHub hosts the source. The commands above build a debug APK for local testing. See [third-party licensing](#license) before publishing binaries.

## Transcribe and export

1. Select audio or video with the Android file picker. You can also paste a single HTTPS YouTube link for a recorded video you have permission to download. Playback restrictions and extractor changes can prevent downloads.
2. Choose a model and tap **Transcribe**. Small is the default. Try Tiny or Base on devices with less available memory. Keep the app open during transcription. Cancelling preserves the previous transcript and can take a moment during native loading or network operations.
3. Edit the transcript and choose **Export**. For SRT and JSON, keep one logical line per timed cue. A blank line omits that cue. Visual wrapping is fine, and edits leave the cue times in place.
4. Export before leaving. The app keeps the transcript in memory and Android can discard the activity under memory pressure.

## Storage and privacy

Whisper runs locally on four CPU threads, with automatic language detection. The app downloads and verifies each selected model on its first use and caches it in private app storage. Cached models work offline with local files. Clear app storage to remove cached models.

| Model | Download |
| --- | ---: |
| Tiny | 32 MB |
| Base | 60 MB |
| Small | 190 MB |
| Medium | 539 MB |

Model downloads and optional YouTube access require internet. The app uses no analytics or cloud speech processing and requests only internet permission. YouTube receives requested links. Choose a local folder for exports if you want to keep them on the device. Temporary decoded audio takes about 230 MB per hour. An interruption can leave temporary files behind. Review names, numbers and timestamps before relying on the transcript.

## Smoke test

Use a short speech recording with a reference sentence. Check that an empty source prompts for a file. Transcribe with Tiny, repeat in airplane mode after the model downloads, then edit a line and check text and timing in the four export formats. Cancel another run and check that the edited transcript remains available. If a model download fails, check that you can retry. If you [report a bug](https://github.com/NotAsh0/whisper-desk/issues), include the Android version, input format, model and steps to reproduce. Use a synthetic sample in public reports.

## License

Whisper Desk source is available under the [MIT License](LICENSE). The Gradle wrapper (scripts and JAR) is distributed under the [Apache License 2.0](licenses/Apache-2.0.txt). The [whisper.cpp submodule](whispercpp) and [quantized models](https://huggingface.co/ggerganov/whisper.cpp) retain their respective upstream terms.

Android APKs bundle [youtubedl-android](https://github.com/JunkFood02/youtubedl-android/blob/master/LICENSE), which carries the GPLv3 license, along with [yt-dlp](https://github.com/yt-dlp/yt-dlp#license) and [FFmpeg](https://ffmpeg.org/legal.html). Before distributing an APK, check the exact packaged components and build options and fulfill the applicable license, notice and corresponding-source requirements.
