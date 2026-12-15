import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request

HOME = Path(os.environ["LOCALAPPDATA"]) / "WhisperDesk"
MODELS = ("tiny", "base", "small", "medium")


def fetch(size, report=print):
    if size not in MODELS:
        raise ValueError("Unknown model")
    folder = Path("D:/Whisper Models") / size
    folder.mkdir(parents=True, exist_ok=True)
    files = ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin")
    if all((folder / name).is_file() for name in files):
        return str(folder)
    repo = "Systran/faster-whisper-" + size
    report("Checking model files…")
    for attempt in range(5):
        try:
            with urllib.request.urlopen("https://huggingface.co/api/models/" + repo + "?blobs=true", timeout=30) as r:
                info = json.load(r)
            break
        except OSError as exc:
            if attempt == 4:
                raise RuntimeError("Could not reach Hugging Face. Check your connection.") from exc
            time.sleep(1)
    for name in files:
        dest = folder / name
        if dest.exists():
            continue
        item = next(x for x in info["siblings"] if x["rfilename"] == name)
        part = dest.with_suffix(".part")
        url = f"https://huggingface.co/{repo}/resolve/{info['sha']}/{name}"
        for attempt in range(10):
            try:
                count = 0
                digest = hashlib.sha256()
                with urllib.request.urlopen(url, timeout=60) as src, part.open("wb") as out:
                    while block := src.read(1024**2):
                        digest.update(block)
                        out.write(block)
                        count += len(block)
                        if name == "model.bin":
                            report(f"Downloading {size} · {count / item['size']:.0%}")
                if count != item["size"] or ("lfs" in item and digest.hexdigest() != item["lfs"]["sha256"]):
                    raise ValueError("Incomplete model file")
                part.replace(dest)
                break
            except Exception as exc:
                if attempt == 9:
                    raise RuntimeError("Model download failed. Check connection and disk space. " + str(exc)) from exc
                report("Retrying download…")
                time.sleep(2)
    return str(folder)
