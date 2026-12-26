import asyncio

from PySide6.QtWidgets import QApplication

from unlock_music_desktop.app import MainWindow


def test_main_window_controls_exist():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    assert window.windowTitle() == "Unlock Music"
    assert not window.windowIcon().isNull()
    assert window.tray_icon.toolTip() == "Unlock Music"
    assert [action.text() for action in window.tray_menu.actions() if not action.isSeparator()] == [
        "显示主窗口",
        "退出",
    ]
    window._tray_available = True
    window.show()
    window.hide()
    assert not window.isVisible()
    window._on_tray_activated(window.tray_icon.ActivationReason.DoubleClick)
    assert window.isVisible()
    assert window.file_button.text() == "导入文件"
    assert window.folder_button.text() == "导入文件夹"
    assert window.start_button.text() == "开始处理"
    assert window.cancel_button.text() == "取消"
    assert window.table.columnCount() == 5
    window.tray_icon.hide()
    window.hide()
    asyncio.create_task(asyncio.sleep(0)) if False else None
