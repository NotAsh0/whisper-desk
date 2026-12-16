import ctypes
import multiprocessing as mp
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from engine import render, stamp, worker
from models import MODELS

DARK, PANEL, PEACH = "#242326", "#39383d", "#ffb68b"
PAPER, INK, MUTED = "#fcfaf6", "#292629", "#706962"
LIGHT = "#c7c3c1"


def label(parent, text, size=10, color=INK, face="Segoe UI", **kw):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=(face, size), bd=0, padx=0, pady=0, **kw)


def button(parent, text, action, bg=PANEL, fg=PAPER):
    b = tk.Button(parent, text=text, command=action, bg=bg, fg=fg, relief="flat",
                  activebackground=PEACH, activeforeground=INK, cursor="hand2",
                  font=("Segoe UI Semibold", 10), bd=0, padx=14, pady=9,
                  disabledforeground="#95908d")
    b.bind("<Enter>", lambda e: b.configure(bg="#ffd2b6" if b["fg"] == INK else "#504e54"))
    b.bind("<Leave>", lambda e: b.configure(bg=b.base))
    b.base = bg
    return b


def wave(parent, heights, width, height, color):
    c = tk.Canvas(parent, bg=parent["bg"], highlightthickness=0, width=width, height=height)
    for i, h in enumerate(heights):
        x = (i + .5) * width / len(heights)
        c.create_line(x, (height-h)/2, x, (height+h)/2, width=4, capstyle="round", fill=color)
    return c


class Desk(tk.Tk):
    def __init__(self):
        super().__init__()
        self.tk.call("tk", "scaling", min(1.5, self.tk.call("tk", "scaling")))
        self.title("Whisper Desk")
        self.iconbitmap(default=str(Path(__file__).with_name("whisper-desk.ico")))
        self.geometry("1080x690")
        self.minsize(860, 650)
        self.configure(bg=PAPER)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.job = self.data = None
        self.path = ""
        self.online = False
        self.dirty = False
        self.size = tk.StringVar(value="small")
        self.url = tk.StringVar()
        self.fmt = tk.StringVar(value="txt")
        self.bind("<Control-o>", lambda e: self.browse())
        self.bind("<Control-s>", lambda e: self.save())
        self.bind("<Control-Return>", lambda e: self.start())
        self.bind("<Escape>", lambda e: self.cancel())

        rail = tk.Frame(self, bg=DARK, width=312)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        left = tk.Frame(rail, bg=DARK)
        left.pack(fill="both", expand=True, padx=26, pady=26)
        logo = tk.Frame(left, bg=DARK)
        logo.pack(fill="x", pady=(0, 34))
        wave(logo, [7,18,30,13,23,8], 39, 38, PEACH).pack(side="left", padx=(0, 11))
        label(logo, "Whisper Desk", 17, PAPER, "Segoe UI Semibold").pack(side="left")
        label(left, "SOURCE", 9, LIGHT, "Segoe UI Semibold").pack(anchor="w")
        tabs = tk.Frame(left, bg=DARK)
        tabs.pack(fill="x", pady=(10, 14))
        self.tabs = []
        for online, title in enumerate(("Local file", "YouTube")):
            b = button(tabs, title, lambda v=online: self.mode(v))
            b.pack(side="left", fill="x", expand=True, padx=(0, 2))
            self.tabs.append(b)
        self.input = tk.Frame(left, bg=DARK, height=112)
        self.input.pack(fill="x")
        self.input.pack_propagate(False)
        self.mode(0)
        tk.Frame(left, bg="#454347", height=1).pack(fill="x", pady=(4, 21))
        label(left, "WHISPER MODEL", 9, LIGHT, "Segoe UI Semibold").pack(anchor="w")
        models = tk.Frame(left, bg=DARK)
        models.pack(fill="x", pady=(10, 12))
        self.options = []
        for name in MODELS:
            b = tk.Radiobutton(models, variable=self.size, value=name, text=name.title(),
                               bg=PANEL, fg=PAPER, selectcolor="#804128", activebackground="#504e54",
                               activeforeground=PAPER, indicatoron=False, relief="flat", bd=0,
                               font=("Segoe UI", 10), pady=8, cursor="hand2", offrelief="flat")
            b.pack(side="left", expand=True, fill="x", padx=(0, 2))
            self.options.append(b)
        label(left, "CPU  ·  INT8   /   Auto language", 10, LIGHT).pack(anchor="w")
        label(left, "Audio stays on this device", 9, LIGHT).pack(side="bottom", pady=(13, 0))
        self.go = button(left, "Transcribe", self.start, PEACH, INK)
        self.go.configure(font=("Segoe UI Semibold", 12), pady=11)
        self.go.pack(side="bottom", fill="x")
        ttk.Style().theme_use("clam")
        ttk.Style().configure("Horizontal.TProgressbar", background=PEACH, troughcolor=PANEL,
                              borderwidth=0, lightcolor=PEACH, darkcolor=PEACH)
        self.bar = ttk.Progressbar(left, mode="indeterminate")
        self.status = label(left, "", 10, PEACH, wraplength=252, justify="left")
        self.status.pack(side="bottom", anchor="w", pady=(0, 12))

        main = tk.Frame(self, bg=PAPER)
        main.pack(fill="both", expand=True, padx=34, pady=26)
        header = tk.Frame(main, bg=PAPER)
        header.pack(fill="x")
        label(header, "Transcript", 22, INK, "Segoe UI Semibold").pack(side="left")
        self.export = button(header, "Export…", self.save, DARK)
        self.export.pack(side="right")
        self.export.configure(state="disabled")
        self.format = ttk.Combobox(header, values=("txt", "md", "srt", "json"), state="readonly",
                                   width=5, textvariable=self.fmt, font=("Consolas", 11))
        self.format.pack(side="right", padx=8, ipady=5)
        self.meta = label(main, "No recording selected", 10, MUTED, anchor="w")
        self.meta.pack(fill="x", pady=(7, 21))
        tk.Frame(main, height=1, bg="#dedad4").pack(fill="x")
        self.note = label(main, "Ctrl + O    Open file          Ctrl + Enter    Transcribe", 10, MUTED)
        self.note.pack(side="bottom", anchor="w", pady=(14, 0))
        tk.Frame(main, height=1, bg="#dedad4").pack(side="bottom", fill="x")
        self.body = tk.Frame(main, bg=PAPER)
        self.body.pack(fill="both", expand=True, pady=18)
        self.empty = tk.Frame(self.body, bg=PAPER)
        self.empty.place(relx=.5, rely=.46, anchor="center")
        wave(self.empty, [2,4,9,5,14,28,12,44,61,39,23,54,81,46,22,9,28,45,25,14,6,11,4,2],
             192, 98, "#ca6a3d").pack(pady=12)
        self.titleline = label(self.empty, "Start with a recording", 19, INK, "Georgia")
        self.titleline.pack()
        self.hint = label(self.empty, "Choose a file or paste a YouTube link.\nYou can edit the transcript here before exporting.",
                          11, MUTED, justify="center", wraplength=390)
        self.hint.pack(pady=12)
        self.editor = tk.Text(self.body, wrap="word", undo=True, font=("Segoe UI", 13),
                              bg=PAPER, fg=INK, insertbackground=INK, selectbackground=PEACH,
                              selectforeground=INK, bd=0, highlightthickness=0, spacing1=9,
                              spacing2=4, spacing3=12)
        self.gutter = tk.Canvas(self.body, width=100, bg=PAPER, highlightthickness=0)
        self.scroll = ttk.Scrollbar(self.body, command=self.editor.yview)
        self.editor.configure(yscrollcommand=self.scroll_view)
        self.editor.bind("<<Modified>>", self.changed)

    def scroll_view(self, first, last):
        self.scroll.set(first, last)
        self.gutter.delete("all")
        if not self.data:
            return
        rows = self.data["segments"]
        for i in range(int(self.editor.index("@0,0").split(".")[0])-1, len(rows)):
            pos = self.editor.dlineinfo(f"{i+1}.0")
            if not pos:
                if i > int(self.editor.index("@0,0").split(".")[0])-1:
                    break
                continue
            self.gutter.create_text(0, pos[1]+pos[4]-16, text=stamp(rows[i]["start"])[:8],
                                    anchor="nw", fill="#95502e", font=("Consolas", 10))

    def changed(self, event):
        if self.editor.edit_modified():
            self.dirty = True
            self.editor.edit_modified(False)
            self.note["text"] = "Edited    ·    Keep one line per timestamp for SRT and JSON"

    def mode(self, online):
        self.online = online
        for i, b in enumerate(self.tabs):
            b.base = PAPER if i == online else PANEL
            b.configure(bg=b.base, fg=INK if i == online else PAPER)
        for child in self.input.winfo_children():
            child.destroy()
        if online:
            self.field = tk.Entry(self.input, textvariable=self.url, bg=PAPER, fg=INK,
                                  font=("Segoe UI", 11), relief="flat")
            self.field.pack(fill="x", ipady=8)
            self.field.focus_set()
            label(self.input, "Paste a video URL you have permission to download.", 10, LIGHT,
                  wraplength=250, justify="left").pack(anchor="w", pady=7)
        else:
            self.field = button(self.input, "Browse files…", self.browse)
            self.field.pack(fill="x")
            label(self.input, (Path(self.path).name if len(Path(self.path).name) <= 30 else "…" + Path(self.path).name[-27:]) or "MP3, WAV, MP4 and more",
                  10, LIGHT, wraplength=248, justify="left").pack(anchor="w", pady=8)

    def browse(self):
        if self.job:
            return
        path = filedialog.askopenfilename(title="Choose audio or video")
        if path:
            self.path = path
            self.mode(0)
            self.status["text"] = ""
            if not self.data:
                self.meta["text"] = Path(path).name
                self.titleline["text"] = "Ready to transcribe"
                self.hint["text"] = "Select a model and press Transcribe.\nThe first run may download model files."

    def start(self):
        if self.job:
            return
        source = self.url.get().strip() if self.online else self.path
        if not source:
            self.status["text"] = "Paste a YouTube URL first." if self.online else "Choose an audio or video file first."
            self.field.focus_set()
            return
        if self.dirty and not messagebox.askyesno("Unsaved transcript", "Replace this transcript if transcription succeeds?"):
            return
        self.pending_source = "YouTube" if self.online else Path(source).name
        self.temp = tempfile.TemporaryDirectory()
        self.pipe, sender = mp.Pipe(False)
        self.job = mp.Process(target=worker, args=(sender, source, self.online, self.size.get(), self.temp.name))
        self.job.start()
        sender.close()
        for w in [*self.tabs, *self.options, self.field, self.editor]:
            w.configure(state="disabled")
        self.go.configure(text="Cancel", command=self.cancel)
        self.status["text"] = "Starting…"
        if not self.data:
            self.titleline["text"] = "Transcribing audio"
            self.hint["text"] = "You can cancel at any time."
        self.bar.configure(mode="indeterminate")
        self.bar.pack(side="bottom", fill="x", pady=(0, 10))
        self.bar.start(15)
        self.timer = self.after(80, self.poll)

    def poll(self):
        if not self.job:
            return
        try:
            while self.pipe.poll():
                msg = self.pipe.recv()
                if isinstance(msg, tuple):
                    self.finish("Couldn't transcribe")
                    messagebox.showerror("Transcription failed", msg[1][:650])
                    return
                if isinstance(msg, dict):
                    self.finish("Transcription complete")
                    self.display(msg)
                    return
                self.status["text"] = msg
                if msg.endswith("%"):
                    self.bar.stop()
                    self.bar.configure(mode="determinate", value=int(msg.split()[-1][:-1]))
                elif self.bar["mode"] == "determinate":
                    self.bar.configure(mode="indeterminate")
                    self.bar.start(15)
                if not self.data:
                    self.titleline["text"] = msg.split(" · ")[0]
        except EOFError:
            self.finish("Worker stopped. Try a smaller model or restart the app.")
            return
        self.timer = self.after(100, self.poll)

    def display(self, result):
        self.data = result
        self.source = self.pending_source
        self.empty.place_forget()
        self.gutter.pack(side="left", fill="y")
        self.scroll.pack(side="right", fill="y")
        self.editor.pack(fill="both", expand=True)
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", "\n".join(s["text"] for s in result["segments"]))
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.mark_set("insert", "1.0")
        self.editor.yview_moveto(0)
        self.editor.focus_set()
        self.dirty = True
        self.export.configure(state="normal")
        self.meta["text"] = (f"{result['language'].upper()}   /   {stamp(result['duration'])[:8]}   /   "
                             f"{result['model'].title()}     ·     {self.source}")
        self.note["text"] = "Click text to edit    ·    Ctrl + S to export"

    def finish(self, status):
        self.job.join(.3)
        self.pipe.close()
        self.job = None
        try:
            self.temp.cleanup()
        except OSError:
            messagebox.showwarning("Temporary file in use", f"Remove leftover audio when unlocked in {self.temp.name}")
        for w in [*self.tabs, *self.options, self.field, self.editor]:
            w.configure(state="normal")
        self.go.configure(text="Transcribe", command=self.start)
        self.bar.stop()
        self.bar.pack_forget()
        self.status["text"] = status
        if not self.data:
            self.titleline["text"] = "Ready to try again"
            self.hint["text"] = "Check your source and press Transcribe."

    def cancel(self):
        if self.job:
            self.after_cancel(self.timer)
            self.job.terminate()
            self.finish("Cancelled")

    def save(self):
        if not self.data:
            return
        fmt = self.fmt.get()
        try:
            content = render(self.data, self.editor.get("1.0", "end-1c"), fmt)
            path = filedialog.asksaveasfilename(initialfile=Path(self.source).stem + "." + fmt,
                                                defaultextension="." + fmt, filetypes=[(fmt.upper(), "*."+fmt)])
            if path:
                if Path(path).suffix.lower() != "." + fmt:
                    raise ValueError(f"Choose a .{fmt} filename for this format.")
                Path(path).write_text(content, encoding="utf-8")
                self.note["text"] = "Saved   ·   " + Path(path).name
                self.dirty = False
        except (ValueError, OSError) as exc:
            messagebox.showerror("Could not export", str(exc))

    def close(self):
        if (self.job or self.dirty) and not messagebox.askyesno("Close Whisper Desk", "Stop any work and discard unsaved edits?"):
            return
        self.cancel()
        self.destroy()


if __name__ == "__main__":
    from windows_shell import configure_app_identity

    configure_app_identity()
    ctypes.windll.user32.SetProcessDPIAware()
    Desk().mainloop()
