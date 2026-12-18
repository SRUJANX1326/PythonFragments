"""
Video Splitter - PyQt6 GUI application
Splits one or many video files (any format, any length) into fixed-length
chunks (default: 60 seconds) using FFmpeg stream-copy (no re-encoding),
so splitting is near-instant even for multi-hour videos.

All clips are saved directly in the output folder (no subfolders).

Requirements:
    pip install PyQt6
    FFmpeg must be installed and available on your system PATH.
    (Download from https://ffmpeg.org/download.html)

Usage:
    python main.py
"""

import os
import sys
import subprocess
import json
import glob
import shutil

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QLineEdit, QSpinBox, QProgressBar,
    QMessageBox, QTextEdit, QListWidget, QAbstractItemView, QComboBox
)

OUTPUT_FORMATS = ["Same as input", "mp4", "mkv", "mov", "avi", "webm", "flv", "m4v"]
DEFAULT_PATTERN = "{name}_part{n}"
INVALID_CHARS = '<>:"/\\|?*'


def find_ffmpeg_tool(tool_name: str) -> str:
    """Find FFmpeg tools via PATH or the standard WinGet installation folder."""
    executable = f"{tool_name}.exe" if os.name == "nt" else tool_name
    found = shutil.which(tool_name)
    if found:
        return found

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    winget_pattern = os.path.join(
        local_app_data, "Microsoft", "WinGet", "Packages",
        "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe",
        "ffmpeg-*-full_build", "bin", executable
    )
    matches = glob.glob(winget_pattern)
    if matches:
        return matches[0]

    raise FileNotFoundError(
        f"Could not find {executable}. Install FFmpeg or add its bin folder to PATH."
    )


FFMPEG_EXE = find_ffmpeg_tool("ffmpeg")
FFPROBE_EXE = find_ffmpeg_tool("ffprobe")


def build_filename(pattern: str, base_name: str, index: int) -> str:
    """Fill {name} and {n} in the pattern and strip characters invalid in filenames."""
    name = pattern.replace("{name}", base_name).replace("{n}", f"{index:03d}")
    name = "".join(c for c in name if c not in INVALID_CHARS).strip()
    return name or f"{base_name}_{index:03d}"


def get_video_duration(input_path: str) -> float:
    """Return duration of the video in seconds using ffprobe."""
    cmd = [
        FFPROBE_EXE, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        input_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(result.stdout)
    return float(info["format"]["duration"])


def chunk_count(duration: float, chunk_seconds: int) -> int:
    return int(duration // chunk_seconds) + (1 if duration % chunk_seconds > 0 else 0)


class SplitWorker(QThread):
    """Runs the FFmpeg splitting jobs for all videos on a background thread."""

    progress = pyqtSignal(int, int)      # (done_chunks, total_chunks) across all videos
    log = pyqtSignal(str)
    finished_ok = pyqtSignal(str, int, int)  # output folder, videos ok, videos failed

    def __init__(self, input_paths: list, output_dir: str, chunk_seconds: int,
                 name_pattern: str, out_format: str):
        super().__init__()
        self.input_paths = input_paths
        self.output_dir = output_dir
        self.chunk_seconds = chunk_seconds
        self.name_pattern = name_pattern
        self.out_format = out_format  # "" = same as input

    def run(self):
        os.makedirs(self.output_dir, exist_ok=True)

        # Pass 1: read durations so overall progress is accurate.
        jobs = []  # (path, chunks)
        failed_count = 0
        for path in self.input_paths:
            try:
                n = chunk_count(get_video_duration(path), self.chunk_seconds)
                if n == 0:
                    raise ValueError("duration is zero")
                jobs.append((path, n))
            except Exception as exc:
                failed_count += 1
                self.log.emit(f"SKIPPED {os.path.basename(path)}: could not read duration ({exc})")

        total_chunks = sum(n for _, n in jobs)
        done_chunks = 0
        ok_count = 0
        used_paths = set()  # output files created in this run, to avoid collisions

        # Pass 2: split each video.
        for path, n in jobs:
            base_name = os.path.splitext(os.path.basename(path))[0]
            orig_ext = os.path.splitext(path)[1] or ".mp4"
            ext = f".{self.out_format}" if self.out_format else orig_ext
            converting = ext.lower() != orig_ext.lower()

            self.log.emit(f"--- {os.path.basename(path)} ({n} clips) ---")
            video_failed = False

            for i in range(n):
                start = i * self.chunk_seconds
                stem = build_filename(self.name_pattern, base_name, i + 1)
                out_name = stem + ext
                k = 2
                while out_name.lower() in used_paths:
                    out_name = f"{stem}_{k}{ext}"
                    k += 1
                used_paths.add(out_name.lower())
                out_path = os.path.join(self.output_dir, out_name)

                def make_cmd(copy_streams: bool):
                    cmd = [FFMPEG_EXE, "-y", "-ss", str(start), "-i", path,
                           "-t", str(self.chunk_seconds)]
                    if copy_streams:
                        cmd += ["-c", "copy", "-avoid_negative_ts", "make_zero"]
                    return cmd + [out_path]

                self.log.emit(f"Creating {out_name} (start={start}s)...")
                proc = subprocess.run(make_cmd(True), capture_output=True, text=True)

                # Stream copy can fail when the target container doesn't support
                # the source codecs; fall back to re-encoding in that case.
                if proc.returncode != 0 and converting:
                    self.log.emit(f"Stream copy not supported for {ext}, re-encoding...")
                    proc = subprocess.run(make_cmd(False), capture_output=True, text=True)

                if proc.returncode != 0:
                    self.log.emit(
                        f"ERROR on {out_name}:\n{proc.stderr[-400:]}"
                    )
                    # Count the rest of this video's chunks as done and move on.
                    done_chunks += n - i
                    self.progress.emit(done_chunks, total_chunks)
                    video_failed = True
                    break

                done_chunks += 1
                self.progress.emit(done_chunks, total_chunks)

            if video_failed:
                failed_count += 1
            else:
                ok_count += 1

        self.finished_ok.emit(self.output_dir, ok_count, failed_count)


class VideoSplitterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Splitter")
        self.setMinimumWidth(620)
        self.setMinimumHeight(560)

        self.output_dir = ""
        self.worker = None

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout()

        # --- Input videos list ---
        layout.addWidget(QLabel("Videos:"))
        self.video_list = QListWidget()
        self.video_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        layout.addWidget(self.video_list)

        list_btn_row = QHBoxLayout()
        add_btn = QPushButton("Add Videos")
        add_btn.clicked.connect(self.add_videos)
        remove_btn = QPushButton("Remove Selected")
        remove_btn.clicked.connect(self.remove_selected)
        clear_btn = QPushButton("Clear All")
        clear_btn.clicked.connect(self.video_list.clear)
        list_btn_row.addWidget(add_btn)
        list_btn_row.addWidget(remove_btn)
        list_btn_row.addWidget(clear_btn)
        list_btn_row.addStretch()
        layout.addLayout(list_btn_row)

        # --- Output folder row ---
        output_row = QHBoxLayout()
        self.output_label = QLineEdit()
        self.output_label.setPlaceholderText("Choose output folder...")
        self.output_label.setReadOnly(True)
        browse_output_btn = QPushButton("Select Folder")
        browse_output_btn.clicked.connect(self.select_output)
        output_row.addWidget(QLabel("Output:"))
        output_row.addWidget(self.output_label)
        output_row.addWidget(browse_output_btn)
        layout.addLayout(output_row)

        # --- Chunk length row ---
        chunk_row = QHBoxLayout()
        chunk_row.addWidget(QLabel("Chunk length (seconds):"))
        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(1, 36000)
        self.chunk_spin.setValue(60)  # default: 1 minute
        chunk_row.addWidget(self.chunk_spin)
        chunk_row.addStretch()
        layout.addLayout(chunk_row)

        # --- File name pattern row ---
        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("File name:"))
        self.name_edit = QLineEdit(DEFAULT_PATTERN)
        self.name_edit.setToolTip("{name} = original video name, {n} = clip number (001, 002, ...)")
        name_row.addWidget(self.name_edit)
        layout.addLayout(name_row)
        layout.addWidget(QLabel("Use {name} for the video name and {n} for the clip number."))

        # --- Output format row ---
        format_row = QHBoxLayout()
        format_row.addWidget(QLabel("Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(OUTPUT_FORMATS)
        format_row.addWidget(self.format_combo)
        format_row.addStretch()
        layout.addLayout(format_row)

        # --- Start button ---
        self.start_btn = QPushButton("Split Videos")
        self.start_btn.clicked.connect(self.start_split)
        layout.addWidget(self.start_btn)

        # --- Progress bar ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        # --- Log output ---
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        self.setLayout(layout)

    def _current_paths(self):
        return [self.video_list.item(i).text() for i in range(self.video_list.count())]

    def add_videos(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select video files",
            "",
            "Video Files (*.mp4 *.mkv *.mov *.avi *.flv *.webm *.wmv *.m4v);;All Files (*)",
        )
        existing = set(self._current_paths())
        for p in paths:
            if p not in existing:
                self.video_list.addItem(p)
                existing.add(p)

    def remove_selected(self):
        for item in self.video_list.selectedItems():
            self.video_list.takeItem(self.video_list.row(item))

    def select_output(self):
        path = QFileDialog.getExistingDirectory(self, "Select output folder")
        if path:
            self.output_dir = path
            self.output_label.setText(path)

    def start_split(self):
        paths = self._current_paths()
        if not paths:
            QMessageBox.warning(self, "Missing input", "Please add at least one video first.")
            return
        if not self.output_dir:
            QMessageBox.warning(self, "Missing output", "Please select an output folder first.")
            return

        pattern = self.name_edit.text().strip() or DEFAULT_PATTERN
        if "{n}" not in pattern:
            QMessageBox.warning(
                self, "Invalid file name",
                "The file name must contain {n} so each clip gets a unique name."
            )
            return

        fmt = self.format_combo.currentText()
        out_format = "" if fmt == "Same as input" else fmt

        self.start_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_box.clear()

        self.worker = SplitWorker(
            paths, self.output_dir, self.chunk_spin.value(), pattern, out_format
        )
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.on_log)
        self.worker.finished_ok.connect(self.on_finished)
        self.worker.start()

    def on_progress(self, current, total):
        pct = int((current / total) * 100) if total else 0
        self.progress_bar.setValue(pct)

    def on_log(self, message):
        self.log_box.append(message)

    def on_finished(self, output_dir, ok_count, failed_count):
        self.start_btn.setEnabled(True)
        self.progress_bar.setValue(100)
        summary = f"{ok_count} video(s) split, {failed_count} failed/skipped."
        self.log_box.append(f"Done! {summary} Saved to: {output_dir}")
        if failed_count:
            QMessageBox.warning(self, "Finished with errors", f"{summary}\nSaved to:\n{output_dir}")
        else:
            QMessageBox.information(self, "Finished", f"{summary}\nSaved to:\n{output_dir}")


def main():
    app = QApplication(sys.argv)
    window = VideoSplitterApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()