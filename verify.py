import ctypes
import json
from pathlib import Path
import time
from unittest.mock import patch

from desk import Desk
from models import HOME


def shot(name):
    app.update()
    time.sleep(.35)
    try:
        from PIL import ImageGrab
    except ImportError:
        return
    hwnd = ctypes.windll.user32.GetParent(app.winfo_id())
    ImageGrab.grab(window=hwnd).save(HOME / (name+".png"))


def wait():
    deadline = time.time()+90
    while app.job:
        assert time.time() < deadline
        app.update()
        time.sleep(.03)
    app.update()


if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    app = Desk()
    app.update()
    print(app.tk.call("tk","scaling"), flush=True)
    shot("empty")
    app.go.invoke()
    assert not app.job
    with patch("desk.filedialog.askopenfilename", return_value=str(HOME/"sample.wav")):
        app.field.invoke()
    app.go.invoke()
    app.cancel()
    assert not app.job
    app.go.invoke()
    app.geometry("860x650")
    shot("busy")
    with patch("desk.messagebox.showerror", side_effect=AssertionError):
        wait()
    assert app.data["language"] == "en" and app.data["model"] == "small"
    app.geometry("1080x690")
    shot("result")
    app.editor.insert("1.0", "Edit ")
    app.update()
    assert app.dirty
    for fmt in ("txt", "md", "json", "srt"):
        app.fmt.set(fmt)
        path = HOME / ("verification."+fmt)
        with patch("desk.filedialog.asksaveasfilename", return_value=str(path)):
            app.export.invoke()
        assert "Edit " in path.read_text(encoding="utf8")
    assert json.loads((HOME/"verification.json").read_text())["segments"][0]["start"] == 0
    app.tabs[1].invoke()
    app.url.set("https://example.org/")
    with patch("desk.messagebox.showerror") as error:
        app.go.invoke()
        wait()
        assert error.called and "YouTube" in str(error.call_args)
    assert app.editor.get("1.0","1.4") == "Edit"
    assert app.source == "sample.wav"
    app.destroy()
    print("Passed")
