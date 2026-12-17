# PythonFragments 🐍

**A growing collection of Python projects, desktop utilities, GUI applications, and reusable coding experiments.**

<p align="center">
  <img src="https://www.python.org/static/community_logos/python-logo-generic.svg" alt="Python logo" width="230"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/GUI-Kivy-2E8B57" alt="Kivy"/>
  <img src="https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white" alt="PyQt6"/>
  <img src="https://img.shields.io/badge/Video-FFmpeg-007808?logo=ffmpeg&logoColor=white" alt="FFmpeg"/>
  <img src="https://img.shields.io/badge/Tools-yt--dlp-222222" alt="yt-dlp"/>
  <img src="https://img.shields.io/badge/Status-Active%20collection-success" alt="Project status"/>
</p>

## What is PythonFragments?

PythonFragments is a collection of small Python applications, experiments, reusable blueprints, and practical desktop tools. It brings together beginner-friendly command-line projects and richer graphical applications in one repository.

The repository currently includes:

- **Small Python projects** such as games, password generation, and random content utilities.
- **GUI applications** built with Kivy and Tkinter.
- **Video editing utilities** for splitting videos and preparing vertical-format clips.
- **A reusable blueprint** for building random-generator programs.

The projects are kept in focused folders so each script can be explored and run independently.

## Project gallery

### Video editing tools

<table>
  <tr>
    <td width="50%">
      <h3>Video Clipping Software</h3>
      <img src="https://img.shields.io/badge/FFmpeg-Video%20splitter-007808?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="FFmpeg video splitter"/>
      <p>PyQt6 desktop tool for splitting one or more videos into fixed-length clips. It uses FFmpeg stream-copy where possible, tracks progress, and supports output naming and format choices.</p>
      <a href="PythonVideoEditorTools/ClippingSoftware.py">View source</a>
    </td>
    <td width="50%">
      <h3>Vertical Resolution Software</h3>
      <img src="https://img.shields.io/badge/16%3A9%20to%209%3A16-Vertical%20video-6C63FF?style=for-the-badge" alt="Vertical video conversion"/>
      <p>PyQt6 utility for converting landscape clips to vertical layouts, adding title and part labels, and processing clips that are already vertical.</p>
      <a href="PythonVideoEditorTools/ResolutionSoftware.py">View source</a>
    </td>
  </tr>
</table>

### Small projects with graphical interfaces

| Project | Description | Source |
|---|---|---|
| Number Guessing Game | Interactive number guessing game with difficulty levels, hints, and replay flow. | [Open](SmallPythonProjects/WithInterface/NumberGuessingGameInterface.py) |
| Password Generator | Kivy interface for generating passwords with selectable strength/length. | [Open](SmallPythonProjects/WithInterface/PasswordGeneratorInterface.py) |
| Random Quote Generator | Kivy app that displays a random quote with an animated interface. | [Open](SmallPythonProjects/WithInterface/RandomQuoteGeneratorInterface.py) |
| YouTube Video Downloader | Tkinter desktop interface built around yt-dlp, with video selection and download controls. | [Open](SmallPythonProjects/WithInterface/YoutubeVideoDownloaderInterface.py) |

### Command-line projects

| Project | Description | Source |
|---|---|---|
| Dice Rolling Game | Rolls a user-selected number of dice. | [Open](SmallPythonProjects/WithoutInterface/DiceRollingGame.py) |
| Number Guessing Game | Guess a randomly selected number across easy, medium, and hard modes. | [Open](SmallPythonProjects/WithoutInterface/NumberGuessingGame.py) |
| Password Generator | Generates random passwords with selectable length/security presets. | [Open](SmallPythonProjects/WithoutInterface/PasswordGenrator.py) |
| Rock Paper Scissors | Play the classic game against a computer opponent. | [Open](SmallPythonProjects/WithoutInterface/RockPaperSisccors.py) |

### Blueprint

- **Random Generator Blueprint** — a starter template for creating interactive random-choice generators. [View source](Blueprint/RandomGeneratorBlueprint.py)

## Technology stack

| Technology | Used for |
|---|---|
| Python | Core language for all projects |
| Kivy | Cross-platform graphical interfaces for selected small projects |
| Tkinter | YouTube downloader desktop interface |
| PyQt6 | Video editing desktop interfaces |
| FFmpeg / FFprobe | Video probing, splitting, conversion, and processing |
| yt-dlp | Video metadata and download workflow in the downloader interface |
| Python standard library | Randomization, file paths, subprocesses, JSON, threading, and other utilities |

<p align="center">
  <img src="https://img.shields.io/badge/Python-Applications-3776AB?logo=python&logoColor=white" alt="Python applications"/>
  <img src="https://img.shields.io/badge/Kivy-Interfaces-2E8B57" alt="Kivy interfaces"/>
  <img src="https://img.shields.io/badge/PyQt6-Desktop%20tools-41CD52?logo=qt&logoColor=white" alt="PyQt6 tools"/>
</p>

## How the repository is organized

```text
PythonFragments/
├── Blueprint/
│   └── RandomGeneratorBlueprint.py
│
├── PythonVideoEditorTools/
│   ├── ClippingSoftware.py
│   └── ResolutionSoftware.py
│
├── SmallPythonProjects/
│   ├── WithInterface/
│   │   ├── NumberGuessingGameInterface.py
│   │   ├── PasswordGeneratorInterface.py
│   │   ├── RandomQuoteGeneratorInterface.py
│   │   └── YoutubeVideoDownloaderInterface.py
│   │
│   └── WithoutInterface/
│       ├── DiceRollingGame.py
│       ├── NumberGuessingGame.py
│       ├── PasswordGenrator.py
│       └── RockPaperSisccors.py
│
└── README.md
```

## Architecture at a glance

The repository is a collection rather than one integrated application. Each script can be launched independently and uses only the dependencies required by that particular project.

```mermaid
flowchart TD
    A[PythonFragments] --> B[Small Python Projects]
    A --> C[Video Editor Tools]
    A --> D[Blueprints]

    B --> E[Command-line scripts]
    B --> F[GUI applications]
    E --> G[Python standard library]
    F --> H[Kivy / Tkinter]

    C --> I[Video Clipping]
    C --> J[Vertical Video Processing]
    I --> K[PyQt6 + FFmpeg]
    J --> K

    D --> L[Random Generator Template]
```

## Getting started

### Prerequisites

- Python 3.x
- Git
- Install the extra dependency only for the project you want to run.
- For video tools, install FFmpeg and make sure both `ffmpeg` and `ffprobe` are available on your system PATH.

### 1. Clone the repository

```bash
git clone https://github.com/SRUJANX1326/PythonFragments.git
cd PythonFragments
```

### 2. Run a command-line project

For example:

```bash
python SmallPythonProjects/WithoutInterface/DiceRollingGame.py
```

Or run the guessing game:

```bash
python SmallPythonProjects/WithoutInterface/NumberGuessingGame.py
```

### 3. Install GUI dependencies

Install Kivy for the Kivy-based applications:

```bash
python -m pip install kivy
```

Run a Kivy project:

```bash
python SmallPythonProjects/WithInterface/NumberGuessingGameInterface.py
```

Install PyQt6 for the video editing tools:

```bash
python -m pip install PyQt6
```

Run the video splitter:

```bash
python PythonVideoEditorTools/ClippingSoftware.py
```

Run the vertical video utility:

```bash
python PythonVideoEditorTools/ResolutionSoftware.py
```

The YouTube downloader uses Tkinter (included with many standard Python installations) and yt-dlp. If needed, install yt-dlp:

```bash
python -m pip install yt-dlp
```

Then run:

```bash
python SmallPythonProjects/WithInterface/YoutubeVideoDownloaderInterface.py
```

Use download tools only for content you own, have permission to download, or that is otherwise lawfully available for download. Follow the relevant platform terms and copyright rules.

## Video tools: notes

### Video Clipping Software

- Select one or more video files.
- Choose the clip duration and output directory.
- Configure the output filename pattern using `{name}` and `{n}`.
- The application uses FFmpeg stream-copy when possible to avoid re-encoding.
- If a requested output container is incompatible with the source streams, it can attempt a re-encode fallback.
- FFprobe is used to read source duration and estimate total progress.

### Vertical Resolution Software

- Supports converting landscape footage into a vertical canvas.
- Can add a title and part label to the output.
- Includes an option for clips that are already vertical and only need text overlays.
- Uses FFmpeg/FFprobe for media inspection and processing.

**Important:** Video processing time and output quality depend on the source media, selected settings, FFmpeg build, and available hardware. Keep a backup of original footage.

## Learning and contribution

This repository is also a place to experiment with Python concepts such as:

- Loops, conditions, functions, and classes.
- Random number and choice generation.
- Input validation and simple game logic.
- GUI layout, events, and state.
- File handling and subprocess execution.
- Background workers and progress reporting.
- Practical integration with command-line media tools.

Suggestions, bug reports, and improvements are welcome. When adding a new project, keep it in a clearly named folder and document its dependencies and run command.

## Known considerations

- The repository does not currently provide one shared dependency file; install dependencies per project as described above.
- GUI behavior can vary by operating system and installed toolkit version.
- FFmpeg must be installed separately; installing PyQt6 alone is not sufficient for video processing.
- Some scripts are learning projects and may benefit from further validation, testing, and refactoring before production use.
- The random-generator blueprint contains placeholder identifiers and is intended to be completed before execution.

## Future improvements

- Add screenshots of each desktop application to a dedicated `assets/` directory.
- Add per-project README files and dependency specifications.
- Add automated tests and consistent input validation.
- Refactor repeated utilities into reusable modules.
- Add packaged releases for selected desktop tools.
- Improve cross-platform setup and troubleshooting documentation.

## Author

**Srujan** — [GitHub: @SRUJANX1326](https://github.com/SRUJANX1326)

If you find these Python projects useful, consider starring the repository or opening an issue with suggestions.

---

<p align="center">
  <i>Small Python projects. Practical tools. Continuous learning. 🐍</i>
</p>
