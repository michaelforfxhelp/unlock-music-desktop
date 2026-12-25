import asyncio
import sys

from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from unlock_music_desktop.app import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Unlock Music")

    window = MainWindow()
    window.show()
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    with loop:
        loop.run_forever()


if __name__ == "__main__":
    main()
