import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from models import fetch

os.environ.update(HF_HUB_DISABLE_TELEMETRY="1", HF_HUB_OFFLINE="1", DO_NOT_TRACK="1")


def youtube(url, folder, report):
    import yt_dlp

    link = urlsplit(url)
    if (link.scheme != "https" or link.netloc.lower() not in
            {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}
            or link.path in ("", "/", "/playlist")):
        raise ValueError("Paste an HTTPS YouTube video link, not a playlist.")

    def progress(data):
        total = data.get("total_bytes") or data.get("total_bytes_estimate")
        if total:
            report(f"Downloading audio · {data.get('downloaded_bytes', 0)/total:.0%}")

    report("Connecting to YouTube…")
    opts = dict(format="bestaudio/best", noplaylist=True, quiet=True, no_warnings=True, noprogress=True,
                cachedir=False, js_runtimes={"node": {}, "deno": {}},
                outtmpl=str(Path(folder) / "source.%(ext)s"),
                progress_hooks=[progress], socket_timeout=25, match_filter=reject_live)
    with yt_dlp.YoutubeDL(opts) as client:
        info = client.extract_info(url, ie_key="Youtube")
        if not info or not info.get("requested_downloads"):
            raise ValueError("Choose a single recorded video available without sign-in.")
        return info["requested_downloads"][0]["filepath"]


def reject_live(info, *, incomplete=False):
    if info.get("is_live"):
        raise ValueError("Live streams are unsupported.")


def decode(path):
    import imageio_ffmpeg
    import numpy as np

    result = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-v", "error",
                             "-protocol_whitelist", "file,pipe", "-i", str(Path(path).resolve()),
                             "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode or not result.stdout:
        raise ValueError("FFmpeg found no readable audio. Check the file and its audio track.")
    return np.frombuffer(result.stdout, np.int16).astype(np.float32) / 32768


def load(size, report):
    folder = fetch(size, report)
    report(f"Loading {size} on CPU…")
    from faster_whisper import WhisperModel
    return WhisperModel(folder, device="cpu", compute_type="int8", cpu_threads=8,
                        local_files_only=True)


def transcribe(model, audio, report):
    report("Detecting language…")
    stream, info = model.transcribe(audio, beam_size=5, vad_filter=True)
    segments = []
    report(f"Transcribing · {info.language.upper()}")
    for s in stream:
        if s.text.strip():
            segments.append(dict(start=s.start, end=s.end, text=s.text.strip()))
        report(f"Transcribing · {info.language.upper()} · {min(1,s.end/info.duration):.0%}")
    if not segments:
        raise ValueError("No speech detected. Try a clearer recording.")
    return dict(language=info.language, duration=info.duration, segments=segments)


def worker(pipe, source, online, size, folder):
    try:
        if online:
            source = youtube(source, folder, pipe.send)
        pipe.send("Reading audio…")
        audio = decode(source)
        result = transcribe(load(size, pipe.send), audio, pipe.send)
        pipe.send(dict(model=size, **result))
    except Exception as exc:
        pipe.send(("error", str(exc) or type(exc).__name__))
    finally:
        pipe.close()


def stamp(seconds):
    minutes, ms = divmod(round(seconds * 1000), 60000)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{ms//1000:02},{ms%1000:03}"


def render(data, text, fmt):
    lines = text.split("\n")
    if not text.strip():
        raise ValueError("The transcript is empty.")
    if fmt == "txt":
        return text + "\n"
    if fmt == "md":
        return "# Transcript\n\n" + "\n\n".join(lines) + "\n"
    if len(lines) != len(data["segments"]):
        raise ValueError("Keep one line per timestamp for SRT and JSON. Undo line changes or export as TXT or Markdown.")
    rows = [dict(s, text=line.strip()) for s, line in zip(data["segments"], lines) if line.strip()]
    if fmt == "json":
        return json.dumps(dict(data, segments=rows), ensure_ascii=False, indent=2)
    return "\n".join(f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}\n"
                     for i, s in enumerate(rows, 1))
