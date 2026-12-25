# Unlock Music Desktop

Python desktop application scaffold using PySide6 and qasync.

## Run from source

From the `unlock-music-desktop` directory:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m unlock_music_desktop
```

The app currently provides the window and event-loop foundation only. File
import, task progress, format handlers, and Windows packaging are later steps.
