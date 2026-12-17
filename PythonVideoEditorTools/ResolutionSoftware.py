#!/usr/bin/env python3
"""PyQt6 GUI: 16:9 -> 9:16 (black bars) and/or burn a title + "Part N" into the top black band.

Modes
  * Convert 16:9 -> 9:16, optionally adding text in the same single encode (cheapest).
  * "Input is already 9:16": only add the text to clips you already converted.

Install:  pip install PyQt6      (and have ffmpeg + ffprobe on PATH)
Run:      python to_vertical_gui.py
"""
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QDialog, QFrame, QFileDialog, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)

VIDEO_EXT = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".flv", ".ts"}
PRESETS = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow"]
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # hide console on Windows
FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\segoeuib.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, creationflags=NO_WINDOW)


def probe_duration(path):
    try:
        return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)]).stdout.strip())
    except Exception:
        return 0.0


def probe_dims(path):
    """Size of the picture as it is DISPLAYED: applies rotation metadata and non-square pixels."""
    try:
        info = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=width,height,sample_aspect_ratio:stream_side_data=rotation:stream_tags=rotate",
                               "-of", "json", str(path)]).stdout)["streams"][0]
        w, h = int(info["width"]), int(info["height"])
        sar = 1.0
        try:
            n, d = info.get("sample_aspect_ratio", "1:1").split(":")
            if int(n) > 0 and int(d) > 0:
                sar = int(n) / int(d)
        except ValueError:
            pass
        rot = 0
        for sd in info.get("side_data_list", []):
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
        rot = rot or int(info.get("tags", {}).get("rotate", 0))
        w = int(round(w * sar))
        if abs(rot) % 180 == 90:
            w, h = h, w
        return w, h
    except Exception:
        return 0, 0


def default_font():
    return next((f for f in FONT_CANDIDATES if Path(f).exists()), "")


def gpu_encoder():
    """Return a hardware H.264 encoder that actually works here, else None."""
    out = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout
    order = ["h264_videotoolbox"] if platform.system() == "Darwin" else []
    order += ["h264_nvenc", "h264_qsv", "h264_amf"]
    for enc in order:
        if enc in out and run(["ffmpeg", "-hide_banner", "-v", "error", "-f", "lavfi", "-i",
                               "color=black:s=256x256:d=0.2", "-pix_fmt", "yuv420p",
                               "-c:v", enc, "-f", "null", "-"]).returncode == 0:
            return enc
    return None


def part_from_name(name):
    m = re.search(r"part[\s_\-.]*0*(\d+)", name, re.I)
    return int(m.group(1)) if m else None


MAX_PATH = 240  # Windows limit is 260; leave headroom


def make_dst(src, outdir, suffix):
    """Safe output path: strips illegal characters, keeps the whole path under the Windows limit
    (long names are shortened in the middle so '_part001' at the end survives)."""
    folder = Path(outdir) if outdir else src.parent
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", src.stem).strip(" .")
    avail = MAX_PATH - len(str(folder)) - 1 - len(suffix) - len(".mp4")
    if len(stem) > avail > 12:
        tail = stem[-min(24, avail // 2):]
        stem = stem[:avail - len(tail) - 1] + "~" + tail
    elif avail <= 12:
        stem = stem[:max(8, avail)]  # folder itself is very long
    dst = folder / f"{stem}{suffix}.mp4"
    if dst.resolve() == src.resolve():
        dst = folder / f"{stem}{suffix}_new.mp4"
    return dst


def fpath(p):
    """Path usable inside an ffmpeg filter string. ffmpeg parses filter options in two passes, so a
    Windows drive colon needs BOTH quotes and a backslash:  'C\\:/Users/me/x.txt'"""
    q = str(p).replace("\\", "/").replace(":", "\\:").replace("'", "\\\\'")
    return "'" + q + "'"


def text_filters(W, H, band, title, part_label, o, tmp):
    """drawtext filters placing title (+ part line) just above the video, inside the top band."""
    if band <= 40 or not (title or part_label):
        return ""
    scale = W / 1080
    fs_title = int(o["text_size"] * scale)
    fs_part = int(fs_title * 0.8)
    margin = int(W * 0.025)
    if title:  # shrink long titles so they fit the width
        fs_title = max(12, min(fs_title, int(W * 0.94 / (0.58 * len(title)))))
    font = f"fontfile={fpath(o['font'])}:" if o["font"] else ""
    filters, bottom = [], band - margin
    for text, fs, col in ((part_label, fs_part, o.get("part_color", o["color"])),
                          (title, fs_title, o["color"])):
        if not text:
            continue
        tf = Path(tmp) / f"t{len(filters)}.txt"
        tf.write_text(text, encoding="utf-8")
        col = "0x" + col.lstrip("#") if re.fullmatch(r"#?[0-9a-fA-F]{6}", col) else col
        filters.append(f"drawtext=textfile={fpath(tf)}:fontsize={fs}:{font}fontcolor={col}:"
                       f"x=(w-text_w)/2:y={bottom}-text_h")
        bottom -= int(fs * 1.3) + int(W * 0.008)
    return ",".join(filters)


ASPECTS = {"16:9": (16, 9), "4:3": (4, 3), "21:9": (21, 9), "1:1": (1, 1), "3:2": (3, 2)}


def detect_top(src, W, H):
    """Find where the picture starts in an already-letterboxed clip (cropdetect). None if unsure."""
    dur = probe_duration(src)
    r = run(["ffmpeg", "-hide_banner", "-ss", str(max(0, dur / 3)), "-t", "3", "-i", str(src),
             "-vf", "cropdetect=limit=24:round=2", "-f", "null", "-"])
    ys = [int(m.group(1)) for m in re.finditer(r"crop=\d+:\d+:\d+:(\d+)", r.stderr)]
    ys = [y for y in ys if 0 < y < H // 2]
    return max(set(ys), key=ys.count) if ys else None


def even(n):
    return max(2, int(n) // 2 * 2)


def output_width(o, sw):
    """Chosen width; 'auto' = match the source but never upscale and cap at 1080."""
    if o["res"] == "auto":
        return even(min(1080, max(360, sw)) if sw else 1080)
    return even(o["res"])


def build_vf(src, o, part_n, tmp):
    """Return the -vf string. Works for any source size, shape, rotation or pixel aspect."""
    sw, sh = probe_dims(src)  # displayed size
    if o["text_only"]:
        W, H = even(sw), even(sh)
        base = "scale=trunc(iw*sar/2)*2:trunc(ih/2)*2,setsar=1,"
        if o["aspect"] == "Auto-detect":
            band = detect_top(src, W, H)
            if band is None:
                band = (H - W * 9 // 16) // 2  # fall back to 16:9
        else:
            ar = ASPECTS[o["aspect"]]
            band = (H - W * ar[1] // ar[0]) // 2
    else:
        W = output_width(o, sw)
        H = even(W * 16 // 9)
        base = (f"scale=trunc(iw*sar/2)*2:ih,setsar=1,"  # fix non-square pixels first
                f"scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,")
        vh = min(H, W * sh // sw) if sw else W * 9 // 16
        band = (H - vh) // 2
    title = o["title"].strip() if o["text_on"] else ""
    part = o["part_pattern"].replace("{n}", str(part_n)) if (o["text_on"] and part_n) else ""
    tx = text_filters(W, H, band, title, part, o, tmp) if o["text_on"] else ""
    return base + (tx + "," if tx else "") + "format=yuv420p"


def build_cmd(src, dst, o, part_n, tmp):
    cmd = ["ffmpeg", "-hide_banner", "-y", "-nostats", "-progress", "pipe:1",
           "-i", str(src), "-vf", build_vf(src, o, part_n, tmp)]
    if o["all_streams"]:
        cmd += ["-map", "0:v", "-map", "0:a", "-map", "0:s?", "-c:s", "mov_text"]
    enc = gpu_encoder() if o["gpu"] else None
    if enc:
        cmd += ["-c:v", enc]
        if enc == "h264_nvenc":
            cmd += ["-preset", "p4", "-cq", str(o["crf"])]
        elif enc == "h264_videotoolbox":
            cmd += ["-q:v", "60"]
        else:
            cmd += ["-global_quality", str(o["crf"])]
    else:
        cmd += ["-c:v", "libx264", "-preset", o["preset"], "-crf", str(o["crf"]),
                "-pix_fmt", "yuv420p"]
    cmd += ["-c:a", "copy"] if o["audio_copy"] else ["-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", str(dst)]
    return cmd, enc


class Worker(QThread):
    log = pyqtSignal(str)
    file_started = pyqtSignal(int, str)
    file_progress = pyqtSignal(int)
    file_done = pyqtSignal(int, bool)
    finished_all = pyqtSignal()

    def __init__(self, jobs, opts):
        super().__init__()
        self.jobs, self.opts = jobs, opts  # jobs: (src, dst, part_n)
        self._stop = False
        self._proc = None

    def cancel(self):
        self._stop = True
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

    def run(self):
        tmp = tempfile.mkdtemp(prefix="vtitle_")
        for i, (src, dst, part_n) in enumerate(self.jobs):
            if self._stop:
                break
            self.file_started.emit(i, Path(src).name)
            dur = probe_duration(src)
            cmd, enc = build_cmd(src, dst, self.opts, part_n, tmp)
            if self.opts["gpu"] and not enc:
                self.log.emit("No working GPU encoder - using CPU (libx264).")
            self.log.emit(f"\n=== {Path(src).name} -> {dst}")
            ok = False
            try:
                self._proc = subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, bufsize=1, creationflags=NO_WINDOW)
                for line in self._proc.stdout:
                    line = line.strip()
                    if line.startswith("out_time_us=") or line.startswith("out_time_ms="):
                        try:  # both keys are microseconds
                            t = int(line.split("=")[1]) / 1_000_000
                            if dur > 0:
                                self.file_progress.emit(min(99, int(t / dur * 100)))
                        except ValueError:
                            pass
                    elif "=" not in line and line:
                        self.log.emit(line)
                ok = self._proc.wait() == 0
                if not ok and len(str(dst)) > 230:
                    self.log.emit(f"Hint: output path is {len(str(dst))} characters long - Windows may reject it. "
                                  "Choose a shorter output folder (e.g. C:\\Clips).")
            except Exception as e:
                self.log.emit(f"Error: {e}")
            if ok:
                self.file_progress.emit(100)
            self.file_done.emit(i, ok)
        shutil.rmtree(tmp, ignore_errors=True)
        self.finished_all.emit()


STYLE = """
* { font-family: "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif; font-size: 13px; }
QWidget { background: #14161c; color: #e6e8ee; }
QScrollArea, QScrollArea > QWidget > QWidget { background: #14161c; border: none; }
QLabel#title { font-size: 20px; font-weight: 700; color: #ffffff; }
QLabel#subtitle, QLabel#hint { color: #8b90a0; }
QLabel#status { color: #b9a8ff; font-weight: 600; }
QGroupBox { background: #1c1f27; border: 1px solid #2a2e3a; border-radius: 12px;
            margin-top: 16px; padding: 14px 12px 12px 12px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 8px; color: #b9a8ff; background: #14161c; border-radius: 6px; }
QGroupBox QWidget { background: transparent; }
QLineEdit, QSpinBox, QComboBox, QListWidget, QPlainTextEdit {
    background: #10121a; border: 1px solid #2a2e3a; border-radius: 8px; padding: 6px 8px;
    selection-background-color: #7c5cff; selection-color: white; }
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border: 1px solid #7c5cff; }
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled { color: #5b6070; background: #161820; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #1c1f27; border: 1px solid #2a2e3a; selection-background-color: #7c5cff; outline: none; }
QListWidget::item { padding: 6px 8px; border-radius: 6px; }
QListWidget::item:selected { background: #7c5cff; color: white; }
QListWidget::item:hover:!selected { background: #262a36; }
QPlainTextEdit { font-family: Consolas, "SF Mono", Menlo, monospace; font-size: 12px; color: #a6e3a1; }
QPushButton { background: #262a36; border: 1px solid #343949; border-radius: 8px; padding: 7px 14px; }
QPushButton:hover { background: #30364a; border-color: #7c5cff; }
QPushButton:disabled { color: #5b6070; background: #1a1c24; border-color: #22252f; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7c5cff, stop:1 #4f8cff);
                      border: none; color: white; font-weight: 700; padding: 10px 24px; font-size: 14px; }
QPushButton#primary:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #9078ff, stop:1 #6aa0ff); }
QPushButton#primary:disabled { background: #2a2e3a; color: #6b7080; }
QPushButton#danger { background: transparent; border: 1px solid #ef4444; color: #ff6b6b; font-weight: 600; padding: 10px 24px; }
QPushButton#danger:hover { background: #ef4444; color: white; }
QPushButton#danger:disabled { border-color: #3a2a2e; color: #5b4448; }
QCheckBox { spacing: 8px; background: transparent; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid #4a5063; background: #10121a; }
QCheckBox::indicator:checked { background: #7c5cff; border-color: #7c5cff; }
QCheckBox::indicator:hover { border-color: #7c5cff; }
QProgressBar { background: #10121a; border: 1px solid #2a2e3a; border-radius: 8px; min-height: 16px; max-height: 16px; text-align: center; color: white; }
QProgressBar::chunk { border-radius: 7px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7c5cff, stop:1 #22d3ee); }
QProgressBar#overall::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #22c55e, stop:1 #a3e635); }
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #3a4054; border-radius: 5px; min-height: 40px; }
QScrollBar::handle:vertical:hover { background: #7c5cff; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QWidget#actionbar { background: #1a1d26; border-top: 1px solid #2a2e3a; }
QWidget#actionbar QLabel { background: transparent; border: none; }
QWidget#actionbar QProgressBar { border-top: 1px solid #2a2e3a; }
QToolTip { background: #1c1f27; color: #e6e8ee; border: 1px solid #7c5cff; padding: 4px; }
"""

COLOR_PRESETS = ["#FFFFFF", "#FFD400", "#00E5FF", "#FF8A00", "#FF4D8D", "#7CFF6B", "#B388FF"]


class ColorPicker(QWidget):
    """Row of preset swatches + a full colour dialog; .value() gives '#RRGGBB'."""

    def __init__(self, default="#FFFFFF"):
        super().__init__()
        self._hex = default
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        for c in COLOR_PRESETS:
            b = QPushButton()
            b.setFixedSize(24, 24)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(c)
            b.setStyleSheet(f"QPushButton {{ background: {c}; border: 2px solid #343949; border-radius: 12px; padding: 0; }}"
                            f"QPushButton:hover {{ border-color: white; }}")
            b.clicked.connect(lambda _=False, c=c: self.set(c))
            lay.addWidget(b)
        more = QPushButton("Custom...")
        more.clicked.connect(self.pick)
        lay.addWidget(more)
        self.preview = QLabel()
        self.preview.setFixedSize(70, 24)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.preview)
        lay.addStretch(1)
        self.set(default)

    def set(self, hex_):
        self._hex = hex_.upper()
        c = QColor(self._hex)
        fg = "#000" if c.lightness() > 140 else "#fff"
        self.preview.setText(self._hex)
        self.preview.setStyleSheet(f"background: {self._hex}; color: {fg}; border-radius: 6px; font-weight: 700; font-size: 11px;")

    def pick(self):
        c = QColorDialog.getColor(QColor(self._hex), self, "Text colour")
        if c.isValid():
            self.set(c.name())

    def value(self):
        return self._hex


def card_row(*widgets):
    h = QHBoxLayout()
    for w in widgets:
        h.addWidget(w)
    return h


class Main(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Vertical Video Converter + Title")
        self.resize(820, 780)
        self.setMinimumSize(560, 360)
        self.worker = None

        # ---- files ----
        self.files = QListWidget()
        self.files.setMinimumHeight(150)
        self.files.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        row = QHBoxLayout()
        for label, fn in (("+ Add files", self.add_files), ("+ Add folder", self.add_folder),
                          ("Remove selected", self.remove_selected), ("Clear", self.files.clear)):
            b = QPushButton(label)
            b.clicked.connect(fn)
            row.addWidget(b)
        fbox = QGroupBox("1  Videos  (drag && drop works)")
        fl = QVBoxLayout(fbox)
        fl.addWidget(self.files)
        fl.addLayout(row)

        self.out = QLineEdit()
        self.out.setPlaceholderText("Same folder as each video")
        b_out = QPushButton("Browse...")
        b_out.clicked.connect(self.pick_out)
        orow = QHBoxLayout()
        orow.addWidget(self.out)
        orow.addWidget(b_out)

        # ---- video options ----
        self.text_only = QCheckBox("Input is already 9:16 - only add the text (skip resize)")
        self.aspect = QComboBox()
        self.aspect.addItems(["Auto-detect"] + list(ASPECTS))
        self.aspect.setToolTip("Only for 'already 9:16' clips: shape of the picture inside the black bars")
        self.aspect.setEnabled(False)
        self.res = QComboBox()
        self.res.addItems(["Auto (match source, max 1080 wide)", "1080 x 1920", "720 x 1280", "480 x 854", "Custom width..."])
        self.custom_w = QSpinBox()
        self.custom_w.setRange(240, 2160)
        self.custom_w.setSingleStep(2)
        self.custom_w.setValue(1080)
        self.custom_w.setSuffix(" px wide (height = 16/9)")
        self.custom_w.setEnabled(False)
        self.res.currentIndexChanged.connect(lambda i: self.custom_w.setEnabled(i == 4))
        self.enc = QComboBox()
        self.enc.addItems(["CPU (libx264)", "GPU (auto-detect)"])
        self.preset = QComboBox()
        self.preset.addItems(PRESETS)
        self.preset.setCurrentText("veryfast")
        self.crf = QSpinBox()
        self.crf.setRange(0, 51)
        self.crf.setValue(20)
        self.crf.setToolTip("Quality: lower = better/larger. 18-23 is typical.")
        self.audio = QComboBox()
        self.audio.addItems(["Copy (no re-encode)", "Re-encode to AAC"])
        self.allstreams = QCheckBox("Keep all audio tracks and subtitles")
        self.enc.currentIndexChanged.connect(lambda i: self.preset.setEnabled(i == 0))
        self.text_only.toggled.connect(lambda c: (self.res.setEnabled(not c), self.aspect.setEnabled(c),
                                                  self.custom_w.setEnabled(not c and self.res.currentIndex() == 4)))

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.addRow("Output folder:", orow)
        form.addRow("", self.text_only)
        form.addRow("Resolution:", self.res)
        form.addRow("", self.custom_w)
        form.addRow("Picture shape:", self.aspect)
        form.addRow("Encoder:", self.enc)
        form.addRow("CPU preset:", self.preset)
        form.addRow("Quality (CRF):", self.crf)
        form.addRow("Audio:", self.audio)
        form.addRow("", self.allstreams)
        box = QGroupBox("2  Video")
        box.setLayout(form)

        # ---- text options ----
        self.text_on = QCheckBox("Add title text in the top black band")
        self.text_on.setChecked(True)
        self.title = QLineEdit()
        self.title.setPlaceholderText("e.g. Classroom of the Elite")
        self.part_mode = QComboBox()
        self.part_mode.addItems(["Auto from filename (partNNN)", "Manual numbering", "No part label"])
        self.part_start = QSpinBox()
        self.part_start.setRange(1, 9999)
        self.part_start.setPrefix("start at ")
        self.part_pattern = QLineEdit("Part {n}")
        self.size = QSpinBox()
        self.size.setRange(16, 200)
        self.size.setValue(64)
        self.size.setToolTip("Title size at 1080 px width; scales with resolution")
        self.color_title = ColorPicker("#FFFFFF")
        self.color_part = ColorPicker("#FFD400")
        self.font = QLineEdit(default_font())
        self.font.setPlaceholderText("Font file (.ttf) - leave empty for ffmpeg default")
        b_font = QPushButton("Browse...")
        b_font.clicked.connect(self.pick_font)
        frow = QHBoxLayout()
        frow.addWidget(self.font)
        frow.addWidget(b_font)
        prow = QHBoxLayout()
        prow.addWidget(self.part_mode, 2)
        prow.addWidget(self.part_start, 1)
        self.part_mode.currentIndexChanged.connect(lambda i: self.part_start.setEnabled(i == 1))
        self.part_start.setEnabled(False)

        tform = QFormLayout()
        tform.setVerticalSpacing(10)
        tform.addRow("Title:", self.title)
        tform.addRow("Part label:", prow)
        tform.addRow("Part text:", self.part_pattern)
        tform.addRow("Title size:", self.size)
        tform.addRow("Title colour:", self.color_title)
        tform.addRow("Part colour:", self.color_part)
        tform.addRow("Font:", frow)
        tbox = QGroupBox("3  Text")
        tl = QVBoxLayout(tbox)
        tl.addWidget(self.text_on)
        inner = QWidget()
        inner.setLayout(tform)
        tl.addWidget(inner)
        self.text_on.toggled.connect(inner.setEnabled)
        self.preview_btn = QPushButton("Preview a frame")
        self.preview_btn.setToolTip("Uses the selected video, or the first one in the list")
        self.preview_btn.clicked.connect(self.preview)
        tl.addWidget(self.preview_btn)

        # ---- log ----
        self.logbox = QPlainTextEdit()
        self.logbox.setReadOnly(True)
        self.logbox.setMinimumHeight(150)
        self.logbox.setMaximumBlockCount(2000)
        lbox = QGroupBox("Log")
        QVBoxLayout(lbox).addWidget(self.logbox)

        # ---- scrollable body ----
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 8, 18, 12)
        bl.setSpacing(6)
        for w in (fbox, box, tbox, lbox):
            bl.addWidget(w)
        bl.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(body)

        # ---- pinned header + action bar ----
        head = QWidget()
        hl = QVBoxLayout(head)
        hl.setContentsMargins(20, 14, 20, 0)
        hl.setSpacing(0)
        t = QLabel("Vertical Video Converter")
        t.setObjectName("title")
        st = QLabel("16:9 -> 9:16 with black bars, plus title and part label")
        st.setObjectName("subtitle")
        hl.addWidget(t)
        hl.addWidget(st)

        self.cur_label = QLabel("Idle")
        self.cur_label.setObjectName("status")
        self.cur_bar = QProgressBar()
        self.all_bar = QProgressBar()
        self.all_bar.setObjectName("overall")
        self.start = QPushButton("Start")
        self.start.setObjectName("primary")
        self.cancel = QPushButton("Cancel")
        self.cancel.setObjectName("danger")
        self.cancel.setEnabled(False)
        self.start.clicked.connect(self.start_run)
        self.cancel.clicked.connect(lambda: self.worker and self.worker.cancel())
        bar = QWidget()
        bar.setObjectName("actionbar")
        barl = QVBoxLayout(bar)
        barl.setContentsMargins(20, 10, 20, 12)
        barl.addWidget(self.cur_label)
        bars = QHBoxLayout()
        bars.addWidget(self.cur_bar, 3)
        bars.addWidget(self.all_bar, 2)
        barl.addLayout(bars)
        brow = QHBoxLayout()
        brow.addStretch(1)
        brow.addWidget(self.cancel)
        brow.addWidget(self.start)
        barl.addLayout(brow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(head)
        lay.addWidget(self.scroll, 1)
        lay.addWidget(bar)
        self.setAcceptDrops(True)

    # ---- drag & drop / list ----
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for u in e.mimeData().urls():
            p = Path(u.toLocalFile())
            if p.is_dir():
                self.add_paths(sorted(f for f in p.iterdir() if f.suffix.lower() in VIDEO_EXT))
            elif p.suffix.lower() in VIDEO_EXT:
                self.add_paths([p])

    def add_paths(self, paths):
        existing = {self.files.item(i).text() for i in range(self.files.count())}
        for p in paths:
            if str(p) not in existing:
                self.files.addItem(str(p))

    def add_files(self):
        exts = " ".join(f"*{e}" for e in sorted(VIDEO_EXT))
        fs, _ = QFileDialog.getOpenFileNames(self, "Select videos", "", f"Videos ({exts});;All files (*)")
        self.add_paths([Path(f) for f in fs])

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Select folder")
        if d:
            self.add_paths(sorted(f for f in Path(d).iterdir() if f.suffix.lower() in VIDEO_EXT))

    def remove_selected(self):
        for it in self.files.selectedItems():
            self.files.takeItem(self.files.row(it))

    def pick_out(self):
        d = QFileDialog.getExistingDirectory(self, "Output folder")
        if d:
            self.out.setText(d)

    def pick_font(self):
        f, _ = QFileDialog.getOpenFileName(self, "Font file", "", "Fonts (*.ttf *.otf *.ttc)")
        if f:
            self.font.setText(f)

    # ---- helpers ----
    def opts(self):
        return {
            "text_only": self.text_only.isChecked(),
            "aspect": self.aspect.currentText(),
            "res": ["auto", 1080, 720, 480, self.custom_w.value()][self.res.currentIndex()],
            "gpu": self.enc.currentIndex() == 1,
            "preset": self.preset.currentText(),
            "crf": self.crf.value(),
            "audio_copy": self.audio.currentIndex() == 0,
            "all_streams": self.allstreams.isChecked(),
            "text_on": self.text_on.isChecked(),
            "title": self.title.text(),
            "part_pattern": self.part_pattern.text() or "Part {n}",
            "text_size": self.size.value(),
            "color": self.color_title.value(),
            "part_color": self.color_part.value(),
            "font": self.font.text().strip(),
        }

    def part_for(self, idx, src):
        m = self.part_mode.currentIndex()
        if m == 0:
            return part_from_name(Path(src).name)
        if m == 1:
            return self.part_start.value() + idx
        return None

    def all_sources(self):
        return [Path(self.files.item(i).text()) for i in range(self.files.count())]

    # ---- preview ----
    def preview(self):
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            return QMessageBox.critical(self, "ffmpeg missing", "ffmpeg/ffprobe not found on PATH.")
        srcs = self.all_sources()
        sel = self.files.currentRow()
        if not srcs:
            return QMessageBox.information(self, "No videos", "Add a video first.")
        idx = sel if sel >= 0 else 0
        o = self.opts()
        tmp = tempfile.mkdtemp(prefix="vtitle_")
        png = Path(tmp) / "preview.png"
        dur = probe_duration(srcs[idx])
        vf = build_vf(srcs[idx], o, self.part_for(idx, srcs[idx]), tmp)
        r = run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-ss", str(min(5, dur / 2)),
                 "-i", str(srcs[idx]), "-vf", vf, "-frames:v", "1", str(png)])
        if r.returncode != 0 or not png.exists():
            shutil.rmtree(tmp, ignore_errors=True)
            return QMessageBox.warning(self, "Preview failed", r.stderr[-1500:] or "unknown error")
        pm = QPixmap(str(png)).scaled(405, 720, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation)
        shutil.rmtree(tmp, ignore_errors=True)
        dlg = QDialog(self)
        dlg.setWindowTitle("Preview")
        lbl = QLabel()
        lbl.setPixmap(pm)
        QVBoxLayout(dlg).addWidget(lbl)
        dlg.exec()

    # ---- run ----
    def start_run(self):
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            return QMessageBox.critical(self, "ffmpeg missing", "ffmpeg/ffprobe not found on PATH.")
        srcs = self.all_sources()
        if not srcs:
            return QMessageBox.information(self, "No videos", "Add some videos first.")
        o = self.opts()
        if o["text_only"] and not o["text_on"]:
            return QMessageBox.information(self, "Nothing to do", "Enable the text option or turn off 'already 9:16'.")
        outdir = Path(self.out.text().strip().strip('"\'')) if self.out.text().strip() else None
        if outdir:
            outdir.mkdir(parents=True, exist_ok=True)
        suffix = "_titled" if o["text_only"] else ("_vertical_titled" if o["text_on"] else "_vertical")
        jobs = []
        for i, s in enumerate(srcs):
            dst = make_dst(s, outdir, suffix)
            jobs.append((s, dst, self.part_for(i, s)))
        self.n_jobs = len(jobs)
        self.all_bar.setMaximum(self.n_jobs)
        self.all_bar.setValue(0)
        self.logbox.clear()
        if o["text_on"] and self.part_mode.currentIndex() == 0:
            for s, _, n in jobs:
                if n is None:
                    self.logbox.appendPlainText(f"Note: no 'partNNN' in {s.name} - no part label.")
        self.worker = Worker(jobs, o)
        self.worker.log.connect(self.logbox.appendPlainText)
        self.worker.file_started.connect(
            lambda i, n: (self.cur_label.setText(f"[{i + 1}/{self.n_jobs}] {n}"), self.cur_bar.setValue(0)))
        self.worker.file_progress.connect(self.cur_bar.setValue)
        self.worker.file_done.connect(self.on_file_done)
        self.worker.finished_all.connect(self.on_finished)
        self.start.setEnabled(False)
        self.cancel.setEnabled(True)
        self.worker.start()

    def on_file_done(self, i, ok):
        self.all_bar.setValue(i + 1)
        if not ok:
            self.logbox.appendPlainText("!! Failed or cancelled")

    def on_finished(self):
        self.start.setEnabled(True)
        self.cancel.setEnabled(False)
        self.cur_label.setText("Finished")

    def closeEvent(self, e):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3000)
        e.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    w = Main()
    w.show()
    sys.exit(app.exec())