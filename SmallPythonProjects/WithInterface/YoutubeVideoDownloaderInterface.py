
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, os, sys, subprocess

try:
    import yt_dlp
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
    import yt_dlp

# ── Palette ───────────────────────────────────────────────────────────────────
BG       = "#0D0D0D"
SURFACE  = "#141414"
CARD     = "#1A1A1A"
CARD2    = "#202020"
BORDER   = "#2A2A2A"
RED      = "#FF0000"
RED_GLOW = "#FF3333"
TEXT     = "#FFFFFF"
TEXT_SUB = "#888888"
TEXT_DIM = "#444444"
SUCCESS  = "#00C853"
WARNING  = "#FFD600"
SEL_BG   = "#2A0000"

FONT_MONO = ("Consolas", 9)
FONT_BODY = ("Segoe UI", 10)
FONT_SM   = ("Segoe UI", 9)
FONT_LOGO = ("Segoe UI Black", 20, "bold")
FONT_BOLD = ("Segoe UI", 10, "bold")


# ── Helpers ───────────────────────────────────────────────────────────────────
def fmt_dur(secs):
    if not secs:
        return "?:??"
    m, s = divmod(int(secs), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def fmt_views(n):
    if not n:
        return ""
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M views"
    if n >= 1_000:
        return f"{n/1_000:.0f}K views"
    return f"{n} views"

def has_ffmpeg():
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
        return result.returncode == 0
    except Exception:
        return False


# ── Custom Widgets ────────────────────────────────────────────────────────────
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, width=140, height=38,
                 bg=RED, fg=TEXT, hover_bg=RED_GLOW, radius=7, font=None, **kwargs):
        super().__init__(parent, width=width, height=height,
                         bg=parent["bg"], highlightthickness=0, **kwargs)
        self._text, self._cmd = text, command
        self._bg, self._hbg, self._fg = bg, hover_bg, fg
        self._r    = radius
        self._font = font or FONT_BOLD
        self._dis  = False
        self._draw(self._bg)
        self.bind("<Enter>",    self._enter)
        self.bind("<Leave>",    self._leave)
        self.bind("<Button-1>", self._click)

    def _draw(self, c):
        self.delete("all")
        w, h, r = self.winfo_reqwidth(), self.winfo_reqheight(), self._r
        for x1,y1,x2,y2,s in [(0,0,r*2,r*2,90),(w-r*2,0,w,r*2,0),
                                (0,h-r*2,r*2,h,180),(w-r*2,h-r*2,w,h,270)]:
            self.create_arc(x1,y1,x2,y2, start=s, extent=90, fill=c, outline="")
        self.create_rectangle(r,0,w-r,h, fill=c, outline="")
        self.create_rectangle(0,r,w,h-r, fill=c, outline="")
        self.create_text(w//2, h//2, text=self._text, fill=self._fg,
                         font=self._font, anchor="center")

    def _enter(self, e):
        if not self._dis:
            self._draw(self._hbg)
            self.config(cursor="hand2")

    def _leave(self, e):
        if not self._dis:
            self._draw(self._bg)

    def _click(self, e):
        if not self._dis and self._cmd:
            self._cmd()

    def set_disabled(self, v):
        self._dis = v
        self._draw(TEXT_DIM if v else self._bg)
        self.config(cursor="arrow" if v else "hand2")


class GlowBar(tk.Canvas):
    def __init__(self, parent, height=6, **kwargs):
        # Do NOT pass width here — let pack/fill="x" control the width
        super().__init__(parent, height=height,
                         bg=BORDER, highlightthickness=0, **kwargs)
        self._h = height
        self._p = 0.0
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, e=None):
        # Called whenever the widget is resized — redraw with actual pixel width
        self._draw()

    def _draw(self):
        try:
            self.delete("all")
        except tk.TclError:
            return
        w = self.winfo_width()
        if w <= 1:
            return
        f = int(w * self._p)
        if f > 0:
            for off, col in [(4,"#660000"),(2,"#AA0000"),(0,RED)]:
                self.create_rectangle(-off,-off,f+off,self._h+off, fill=col, outline="")

    def set(self, p):
        self._p = max(0.0, min(1.0, p))
        self._draw()


# ── Video List Row ────────────────────────────────────────────────────────────
class VideoItem(tk.Frame):
    def __init__(self, parent, info: dict, index: int, on_toggle, **kwargs):
        super().__init__(parent, bg=CARD if index % 2 == 0 else CARD2,
                         cursor="hand2", **kwargs)
        self._info      = info
        self._on_toggle = on_toggle
        self._var       = tk.BooleanVar(value=False)
        self._build()
        self.bind("<Button-1>", self._click)
        for w in self.winfo_children():
            w.bind("<Button-1>", self._click)

    def _build(self):
        bg = self["bg"]
        self._cb = tk.Checkbutton(self, variable=self._var, bg=bg,
                                  activebackground=bg, selectcolor="#330000",
                                  fg=RED, command=self._toggled)
        self._cb.pack(side="left", padx=(8, 0))

        idx = self._info.get("_index", "")
        tk.Label(self, text=f"{idx}.", font=FONT_MONO,
                 bg=bg, fg=TEXT_DIM, width=4, anchor="e").pack(side="left")

        title = self._info.get("title", "Unknown")
        self._title_lbl = tk.Label(self, text=title, font=FONT_SM,
                                   bg=bg, fg=TEXT, anchor="w",
                                   wraplength=340, justify="left")
        self._title_lbl.pack(side="left", fill="x", expand=True, padx=8, pady=6)

        meta = fmt_dur(self._info.get("duration"))
        v    = fmt_views(self._info.get("view_count"))
        if v:
            meta += f"  ·  {v}"
        tk.Label(self, text=meta, font=FONT_MONO,
                 bg=bg, fg=TEXT_SUB, anchor="e").pack(side="right", padx=10)

    def _click(self, e=None):
        self._var.set(not self._var.get())
        self._toggled()

    def _toggled(self):
        hl = SEL_BG if self._var.get() else self["bg"]
        for w in [self] + list(self.winfo_children()):
            try:
                w.config(bg=hl)
            except Exception:
                pass
        self._on_toggle()

    @property
    def selected(self):
        return self._var.get()

    @property
    def info(self):
        return self._info


# ── Main App ──────────────────────────────────────────────────────────────────
class YouTubeDownloader(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("YT Downloader")
        self.configure(bg=BG)
        self.resizable(True, False)
        self.minsize(680, 560)
        self._save_dir     = os.path.expanduser("~/Downloads")
        self._cancel_flag  = False
        self._video_items  = []
        self._total_videos = 1
        self._done_videos  = 0
        self._build_ui()
        self._center_window()

    def _center_window(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(self.winfo_screenwidth()-w)//2}+{(self.winfo_screenheight()-h)//2}")

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Header
        hdr = tk.Frame(self, bg=SURFACE)
        hdr.pack(fill="x")
        tk.Label(hdr, text="▶  YT Downloader", font=FONT_LOGO,
                 bg=SURFACE, fg=TEXT).pack(side="left", padx=22, pady=12)
        tk.Label(hdr, text="video · channel · playlist", font=("Segoe UI", 9),
                 bg=SURFACE, fg=TEXT_DIM).pack(side="right", padx=22)
        tk.Frame(self, bg=RED, height=2).pack(fill="x")

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=18)

        # URL bar
        tk.Label(body, text="VIDEO / CHANNEL / PLAYLIST URL",
                 font=("Segoe UI", 8, "bold"), bg=BG, fg=TEXT_SUB
                 ).pack(anchor="w", pady=(0, 5))

        url_wrap  = tk.Frame(body, bg=BORDER, pady=1)
        url_wrap.pack(fill="x")
        url_inner = tk.Frame(url_wrap, bg=CARD)
        url_inner.pack(fill="x")

        self.url_var = tk.StringVar()
        self.url_entry = tk.Entry(url_inner, textvariable=self.url_var,
                                  font=FONT_BODY, bg=CARD, fg=TEXT,
                                  insertbackground=RED, relief="flat",
                                  highlightthickness=0)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=12, pady=9)
        self.url_entry.bind("<Return>", lambda e: self._fetch_info())

        self.fetch_btn = RoundedButton(url_inner, "FETCH", self._fetch_info,
                                       width=100, height=34)
        self.fetch_btn.pack(side="right", padx=6, pady=5)

        # Tabs
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TNotebook",     background=BG, borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background=SURFACE, foreground=TEXT_SUB,
                        padding=[14,6], font=FONT_SM)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", CARD)],
                  foreground=[("selected", TEXT)])
        style.configure("TCombobox", fieldbackground=CARD, background=CARD,
                        foreground=TEXT, selectbackground=RED,
                        selectforeground=TEXT, borderwidth=0, arrowcolor=RED)

        self.nb = ttk.Notebook(body, style="Dark.TNotebook")
        self.nb.pack(fill="both", expand=True, pady=(12,0))

        self.tab_single = tk.Frame(self.nb, bg=BG)
        self.nb.add(self.tab_single, text="  Single Video  ")
        self._build_single_tab(self.tab_single)

        self.tab_list = tk.Frame(self.nb, bg=BG)
        self.nb.add(self.tab_list, text="  Channel / Playlist  ")
        self._build_list_tab(self.tab_list)

        self._build_controls(body)
        self._build_progress(body)
        self._build_log(body)

    # ── Single tab ────────────────────────────────────────────────────────────
    def _build_single_tab(self, parent):
        card = tk.Frame(parent, bg=CARD)
        card.pack(fill="x", padx=2, pady=10)
        left = tk.Frame(card, bg=CARD)
        left.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        self.vid_title_lbl = tk.Label(left, text="No video loaded.",
                                      font=("Segoe UI", 11, "bold"),
                                      bg=CARD, fg=TEXT_SUB,
                                      wraplength=420, justify="left")
        self.vid_title_lbl.pack(anchor="w")
        self.vid_meta_lbl  = tk.Label(left, text="", font=FONT_SM,
                                      bg=CARD, fg=TEXT_SUB)
        self.vid_meta_lbl.pack(anchor="w", pady=(5,0))

    # ── Playlist tab ──────────────────────────────────────────────────────────
    def _build_list_tab(self, parent):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(8,4), padx=2)

        self.list_info_lbl = tk.Label(
            bar, text="Fetch a channel or playlist URL to browse videos.",
            font=FONT_SM, bg=BG, fg=TEXT_SUB)
        self.list_info_lbl.pack(side="left")

        RoundedButton(bar, "NONE", self._select_none, width=58, height=26,
                      bg="#222", hover_bg="#333",
                      font=("Segoe UI", 8, "bold")).pack(side="right", padx=(4,0))
        RoundedButton(bar, "ALL",  self._select_all,  width=58, height=26,
                      bg="#222", hover_bg="#333",
                      font=("Segoe UI", 8, "bold")).pack(side="right")
        self.sel_count_lbl = tk.Label(bar, text="", font=FONT_SM, bg=BG, fg=RED)
        self.sel_count_lbl.pack(side="right", padx=10)

        list_outer = tk.Frame(parent, bg=BORDER, pady=1)
        list_outer.pack(fill="both", expand=True, padx=2, pady=(0,6))
        wrap = tk.Frame(list_outer, bg=CARD)
        wrap.pack(fill="both", expand=True)

        self.list_canvas = tk.Canvas(wrap, bg=CARD, highlightthickness=0, height=260)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.list_canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = tk.Frame(self.list_canvas, bg=CARD)
        self._list_win  = self.list_canvas.create_window(
            (0,0), window=self.list_frame, anchor="nw")

        self.list_frame.bind("<Configure>",
            lambda e: self.list_canvas.configure(
                scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>",
            lambda e: self.list_canvas.itemconfig(self._list_win, width=e.width))
        self.list_canvas.bind("<MouseWheel>",
            lambda e: self.list_canvas.yview_scroll(-1*(e.delta//120), "units"))

    # ── Shared controls ───────────────────────────────────────────────────────
    def _build_controls(self, parent):
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(10,0))

        fmt_col = tk.Frame(row, bg=BG)
        fmt_col.pack(side="left", fill="x", expand=True, padx=(0,12))
        tk.Label(fmt_col, text="FORMAT / QUALITY", font=("Segoe UI",8,"bold"),
                 bg=BG, fg=TEXT_SUB).pack(anchor="w", pady=(0,5))
        self.format_var = tk.StringVar(value="Best Quality (Video+Audio)")
        cb = ttk.Combobox(fmt_col, textvariable=self.format_var,
                          state="readonly", font=FONT_BODY)
        cb["values"] = ["Best Quality (Video+Audio)",
                        "Best Audio Only (MP3)",
                        "Best Audio Only (M4A)",
                        "720p","480p","360p"]
        cb.pack(fill="x", ipady=6)

        dir_col = tk.Frame(row, bg=BG)
        dir_col.pack(side="left", fill="x", expand=True)
        tk.Label(dir_col, text="SAVE TO", font=("Segoe UI",8,"bold"),
                 bg=BG, fg=TEXT_SUB).pack(anchor="w", pady=(0,5))
        di = tk.Frame(dir_col, bg=CARD)
        di.pack(fill="x")
        self.dir_lbl = tk.Label(di, text=self._save_dir, font=FONT_SM,
                                bg=CARD, fg=TEXT_SUB, anchor="w", width=28)
        self.dir_lbl.pack(side="left", padx=8, pady=7, fill="x", expand=True)
        RoundedButton(di, "BROWSE", self._browse, width=80, height=30,
                      bg="#222", hover_bg="#333").pack(side="right", padx=5, pady=4)

        btn_row = tk.Frame(parent, bg=BG)
        btn_row.pack(fill="x", pady=(10,0))
        self.dl_btn = RoundedButton(btn_row, "⬇  DOWNLOAD", self._start_download,
                                    width=190, height=44,
                                    font=("Segoe UI", 11, "bold"))
        self.dl_btn.pack(side="left")
        self.cancel_btn = RoundedButton(btn_row, "CANCEL", self._cancel,
                                        width=90, height=44,
                                        bg="#222", hover_bg="#333")
        self.cancel_btn.pack(side="left", padx=(10,0))
        self.cancel_btn.set_disabled(True)

    def _build_progress(self, parent):
        f = tk.Frame(parent, bg=BG)
        f.pack(fill="x", pady=(10,4))
        self.status_lbl = tk.Label(f, text="Ready.", font=FONT_BODY,
                                   bg=BG, fg=TEXT_SUB)
        self.status_lbl.pack(anchor="w")
        self.prog_bar = GlowBar(f)
        self.prog_bar.pack(fill="x", pady=(5,3))
        prow = tk.Frame(f, bg=BG)
        prow.pack(fill="x")
        self.pct_lbl   = tk.Label(prow, text="0%", font=FONT_MONO, bg=BG, fg=TEXT_SUB)
        self.speed_lbl = tk.Label(prow, text="",   font=FONT_MONO, bg=BG, fg=TEXT_SUB)
        self.eta_lbl   = tk.Label(prow, text="",   font=FONT_MONO, bg=BG, fg=TEXT_SUB)
        self.pct_lbl.pack(side="left")
        self.eta_lbl.pack(side="right")
        self.speed_lbl.pack(side="right", padx=16)

    def _build_log(self, parent):
        tk.Label(parent, text="LOG", font=("Segoe UI",8,"bold"),
                 bg=BG, fg=TEXT_DIM).pack(anchor="w", pady=(6,3))
        outer = tk.Frame(parent, bg=BORDER, pady=1)
        outer.pack(fill="x")
        inner = tk.Frame(outer, bg="#0A0A0A")
        inner.pack(fill="x")
        self.log_text = tk.Text(inner, height=6, font=FONT_MONO,
                                bg="#0A0A0A", fg="#44FF44",
                                insertbackground=RED, relief="flat",
                                wrap="word", state="disabled",
                                highlightthickness=0)
        sb = ttk.Scrollbar(inner, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.pack(side="left", fill="both", expand=True, padx=8, pady=6)
        sb.pack(side="right", fill="y")
        self._log("Welcome! Paste a video, channel, or playlist URL and click FETCH.")

    # ── Utility ───────────────────────────────────────────────────────────────
    def _log(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _set_status(self, msg, color=TEXT_SUB):
        self.status_lbl.config(text=msg, fg=color)

    def _browse(self):
        d = filedialog.askdirectory(initialdir=self._save_dir)
        if d:
            self._save_dir = d
            self.dir_lbl.config(text=d)

    def _select_all(self):
        for item in self._video_items:
            item._var.set(True)
            item._toggled()

    def _select_none(self):
        for item in self._video_items:
            item._var.set(False)
            item._toggled()

    def _on_toggle(self):
        n = sum(1 for i in self._video_items if i.selected)
        self.sel_count_lbl.config(text=f"{n} selected" if n else "")

    # ── Fetch ─────────────────────────────────────────────────────────────────
    def _fetch_info(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a URL.")
            return
        self._set_status("Fetching info…", WARNING)
        self.fetch_btn.set_disabled(True)
        self._clear_list()
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def _fetch_worker(self, url):
        try:
            opts = {
                "quiet": True, "no_warnings": True,
                "skip_download": True,
                "extract_flat": "in_playlist",
                "ignoreerrors": True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            self.after(0, lambda: self._on_info(info))
        except Exception as e:
            err = str(e)
            self.after(0, lambda: self._on_fetch_error(err))

    def _on_info(self, info):
        self.fetch_btn.set_disabled(False)
        if info is None:
            self._on_fetch_error("Could not fetch info.")
            return
        entries = info.get("entries")
        if entries:
            self.nb.select(self.tab_list)
            self._populate_list(info, list(entries))
        else:
            self.nb.select(self.tab_single)
            self._show_single_info(info)

    def _show_single_info(self, info):
        title    = info.get("title", "Unknown")
        uploader = info.get("uploader", "Unknown")
        dur      = fmt_dur(info.get("duration"))
        views    = fmt_views(info.get("view_count"))
        self.vid_title_lbl.config(text=title, fg=TEXT)
        meta = f"👤 {uploader}   ⏱ {dur}"
        if views:
            meta += f"   👁 {views}"
        self.vid_meta_lbl.config(text=meta)
        self._set_status("Video loaded. Choose format and download.", SUCCESS)
        self._log(f"✔ Video: {title} ({dur})")

    def _populate_list(self, info, entries):
        title    = info.get("title", "Channel / Playlist")
        count    = len(entries)
        uploader = info.get("uploader") or info.get("channel") or ""
        label    = f"📋 {title}"
        if uploader:
            label += f"  ·  {uploader}"
        label += f"  ·  {count} videos"
        self.list_info_lbl.config(text=label)
        self._set_status(f"Loaded {count} videos. Select and download.", SUCCESS)
        self._log(f"✔ Playlist/Channel: {title} ({count} videos)")
        for idx, entry in enumerate(entries, 1):
            if entry is None:
                continue
            entry["_index"] = idx
            item = VideoItem(self.list_frame, entry, idx-1, self._on_toggle)
            item.pack(fill="x")
            self._video_items.append(item)

    def _clear_list(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        self._video_items.clear()
        self.sel_count_lbl.config(text="")
        self.list_info_lbl.config(
            text="Fetch a channel or playlist URL to browse videos.")
        self.vid_title_lbl.config(text="No video loaded.", fg=TEXT_SUB)
        self.vid_meta_lbl.config(text="")

    def _on_fetch_error(self, err):
        self.fetch_btn.set_disabled(False)
        self._set_status("Failed to fetch info.", "#FF4444")
        self._log(f"✘ Error: {err}")

    # ── Download ──────────────────────────────────────────────────────────────
    def _start_download(self):
        url = self.url_var.get().strip()
        fmt = self.format_var.get()
        tab = self.nb.index(self.nb.select())

        if tab == 1:
            selected = [item.info for item in self._video_items if item.selected]
            if not selected:
                messagebox.showwarning("Nothing selected",
                                       "Please select at least one video.")
                return
            urls = []
            for v in selected:
                u = v.get("url") or v.get("webpage_url") or v.get("id") or ""
                if u and not u.startswith("http"):
                    u = f"https://www.youtube.com/watch?v={u}"
                if u:
                    urls.append(u)
            self._log(f"⬇ Queued {len(urls)} video(s)…")
        else:
            if not url:
                messagebox.showwarning("No URL", "Please enter a YouTube URL.")
                return
            urls = [url]

        self._cancel_flag  = False
        self._total_videos = len(urls)
        self._done_videos  = 0
        self.dl_btn.set_disabled(True)
        self.cancel_btn.set_disabled(False)
        self.prog_bar.set(0)
        self._set_status("Starting download…", WARNING)
        threading.Thread(target=self._dl_worker, args=(urls, fmt),
                         daemon=True).start()

    def _build_ydl_opts(self, fmt):
        outtmpl = os.path.join(self._save_dir, "%(title)s.%(ext)s")
        ffmpeg  = has_ffmpeg()
        base    = {
            "outtmpl":        outtmpl,
            "progress_hooks": [self._progress_hook],
            "quiet":          True,
            "no_warnings":    True,
            "ignoreerrors":   True,
        }
        if not ffmpeg:
            self.after(0, lambda: self._log(
                "⚠ ffmpeg not found — best single-stream. "
                "Install ffmpeg for merged quality."))

        if fmt == "Best Quality (Video+Audio)":
            base["format"] = "bestvideo+bestaudio/best" if ffmpeg else "best"
            if ffmpeg:
                base["merge_output_format"] = "mp4"
        elif fmt == "Best Audio Only (MP3)":
            if ffmpeg:
                base["format"] = "bestaudio/best"
                base["postprocessors"] = [{"key": "FFmpegExtractAudio",
                                           "preferredcodec": "mp3",
                                           "preferredquality": "192"}]
            else:
                base["format"] = "bestaudio[ext=m4a]/bestaudio/best"
        elif fmt == "Best Audio Only (M4A)":
            base["format"] = "bestaudio[ext=m4a]/bestaudio/best"
        elif fmt == "720p":
            base["format"] = ("bestvideo[height<=720]+bestaudio/best[height<=720]"
                              if ffmpeg else "best[height<=720]/best")
            if ffmpeg: base["merge_output_format"] = "mp4"
        elif fmt == "480p":
            base["format"] = ("bestvideo[height<=480]+bestaudio/best[height<=480]"
                              if ffmpeg else "best[height<=480]/best")
            if ffmpeg: base["merge_output_format"] = "mp4"
        elif fmt == "360p":
            base["format"] = ("bestvideo[height<=360]+bestaudio/best[height<=360]"
                              if ffmpeg else "best[height<=360]/best")
            if ffmpeg: base["merge_output_format"] = "mp4"
        return base

    def _dl_worker(self, urls, fmt):
        opts = self._build_ydl_opts(fmt)
        for i, url in enumerate(urls, 1):
            if self._cancel_flag:
                break
            self.after(0, lambda i=i: self._set_status(
                f"Downloading {i}/{self._total_videos}…", WARNING))
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([url])
                self._done_videos += 1
                self.after(0, lambda i=i: self._log(
                    f"✔ [{i}/{self._total_videos}] Done"))
            except yt_dlp.utils.DownloadCancelled:
                break
            except Exception as e:
                err = str(e)
                self.after(0, lambda err=err, i=i: self._log(
                    f"✘ [{i}] Error: {err}"))

        if self._cancel_flag:
            self.after(0, self._on_dl_cancelled)
        else:
            self.after(0, self._on_dl_done)

    def _progress_hook(self, d):
        if self._cancel_flag:
            raise yt_dlp.utils.DownloadCancelled("User cancelled")
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            dled  = d.get("downloaded_bytes", 0)
            speed = d.get("speed") or 0
            eta   = d.get("eta")   or 0
            pct   = dled / total if total else 0
            overall = (self._done_videos + pct) / max(self._total_videos, 1)
            spd_s   = (f"{speed/1024:.0f} KB/s" if speed < 1_048_576
                       else f"{speed/1_048_576:.1f} MB/s")
            eta_s   = f"ETA {eta}s" if eta else ""
            fname   = os.path.basename(d.get("filename", ""))
            self.after(0, lambda p=overall, sp=spd_s, et=eta_s, f=fname:
                       self._update_progress(p, sp, et, f"Downloading: {f}"))
        elif status == "finished":
            overall = (self._done_videos + 1) / max(self._total_videos, 1)
            self.after(0, lambda p=overall:
                       self._update_progress(p, "", "", "Processing…"))

    def _update_progress(self, pct, speed, eta, msg):
        self.prog_bar.set(pct)
        self.pct_lbl.config(text=f"{pct*100:.1f}%")
        self.speed_lbl.config(text=speed)
        self.eta_lbl.config(text=eta)
        self._set_status(msg, WARNING)

    def _on_dl_done(self):
        self._reset_buttons()
        self.prog_bar.set(1.0)
        self.pct_lbl.config(text="100%")
        n = self._done_videos
        self._set_status(f"✔ {n} video(s) saved to {self._save_dir}", SUCCESS)
        self._log(f"✔ All done — {n} file(s) → {self._save_dir}")

    def _on_dl_cancelled(self):
        self._reset_buttons()
        self.prog_bar.set(0)
        self._set_status("Download cancelled.", TEXT_SUB)
        self._log(f"⚠ Cancelled. ({self._done_videos} already saved)")

    def _cancel(self):
        self._cancel_flag = True
        self._set_status("Cancelling after current file…", WARNING)

    def _reset_buttons(self):
        self.dl_btn.set_disabled(False)
        self.cancel_btn.set_disabled(True)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        app = YouTubeDownloader()
        app.mainloop()
    except KeyboardInterrupt:
        pass