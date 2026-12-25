import asyncio

from PySide6.QtWidgets import QApplication

from unlock_music_desktop.app import MainWindow


def test_main_window_controls_exist():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window.windowTitle() == "Unlock Music"
    assert window.file_button.text() == "导入文件"
    assert window.folder_button.text() == "导入文件夹"
    assert window.start_button.text() == "开始处理"
    assert window.cancel_button.text() == "取消"
    assert window.table.columnCount() == 5
    window.close()
    asyncio.create_task(asyncio.sleep(0)) if False else None
