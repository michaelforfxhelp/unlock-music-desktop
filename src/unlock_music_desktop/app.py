from pathlib import Path
import sys

import asyncio
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QAction, QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QMenu,
    QApplication,
    QSystemTrayIcon,
)

from unlock_music_desktop.core.queue import TaskQueue
from unlock_music_desktop.core.tasks import scan_paths
from unlock_music_desktop.core.output import ConflictPolicy, OutputPlan
from unlock_music_desktop.core.interfaces import DecodeConfig, ProgressEvent
from unlock_music_desktop.formats.catalog import find_format
from unlock_music_desktop.formats.registry import registry
import unlock_music_desktop.formats


def application_icon() -> QIcon:
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir is not None:
        icon_path = Path(bundle_dir) / "app.png"
    else:
        icon_path = Path(__file__).resolve().parents[2] / "app.png"
    return QIcon(str(icon_path))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Unlock Music")
        icon = application_icon()
        self.setWindowIcon(icon)
        app = QApplication.instance()
        if app is not None:
            app.setWindowIcon(icon)
        self.resize(980, 620)
        self._sources: list[Path] = []
        self._source_roots: list[Path] = []
        self._queue: TaskQueue | None = None
        self._exit_requested = False
        self._tray_available = QSystemTrayIcon.isSystemTrayAvailable()

        self.tray_icon = QSystemTrayIcon(icon, self)
        self.tray_icon.setToolTip("Unlock Music")
        self.tray_menu = QMenu(self)
        show_action = QAction("显示主窗口", self)
        show_action.triggered.connect(self.show_window)
        self.tray_menu.addAction(show_action)
        self.tray_menu.addSeparator()
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.exit_application)
        self.tray_menu.addAction(exit_action)
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        if self._tray_available:
            self.tray_icon.show()

        title = QLabel("音乐文件处理")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 22px; font-weight: 600;")

        self.file_button = QPushButton("导入文件")
        self.folder_button = QPushButton("导入文件夹")
        self.start_button = QPushButton("开始处理")
        self.cancel_button = QPushButton("取消")
        self.cancel_button.setEnabled(False)

        self.recursive_checkbox = QCheckBox("递归扫描子文件夹")
        self.recursive_checkbox.setChecked(True)
        self.preserve_dirs_checkbox = QCheckBox("保留相对目录结构")

        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("选择输出目录")
        self.output_button = QPushButton("选择输出目录")

        self.conflict_combo = QComboBox()
        self.conflict_combo.addItem("自动改名", ConflictPolicy.RENAME.value)
        self.conflict_combo.addItem("跳过已存在", ConflictPolicy.SKIP.value)
        self.conflict_combo.addItem("覆盖已存在", ConflictPolicy.OVERWRITE.value)

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.file_button)
        top_layout.addWidget(self.folder_button)
        top_layout.addWidget(self.recursive_checkbox)
        top_layout.addWidget(self.preserve_dirs_checkbox)
        top_layout.addStretch()
        top_layout.addWidget(self.start_button)
        top_layout.addWidget(self.cancel_button)

        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel("输出目录:"))
        output_layout.addWidget(self.output_edit)
        output_layout.addWidget(self.output_button)
        output_layout.addWidget(QLabel("同名策略:"))
        output_layout.addWidget(self.conflict_combo)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["文件", "格式", "状态", "进度", "错误"])
        self.table.horizontalHeader().setStretchLastSection(True)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        layout = QVBoxLayout()
        layout.addWidget(title)
        layout.addLayout(top_layout)
        layout.addLayout(output_layout)
        layout.addWidget(self.table)
        layout.addWidget(self.progress)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        self.file_button.clicked.connect(self.import_files)
        self.folder_button.clicked.connect(self.import_folder)
        self.output_button.clicked.connect(self.choose_output_directory)
        self.start_button.clicked.connect(self.start_processing)
        self.cancel_button.clicked.connect(self.cancel_processing)

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def exit_application(self) -> None:
        self._exit_requested = True
        self.tray_icon.hide()
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if (
            event.type() == QEvent.Type.WindowStateChange
            and self.isMinimized()
            and self._tray_available
        ):
            self.hide()

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._exit_requested or not self._tray_available:
            self.tray_icon.hide()
            event.accept()
            app = QApplication.instance()
            if app is not None:
                app.quit()
            return

        self.hide()
        event.ignore()

    def choose_output_directory(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if folder:
            self.output_edit.setText(folder)

    def import_files(self) -> None:
        names, _ = QFileDialog.getOpenFileNames(self, "选择音乐文件")
        if names:
            paths = [Path(name) for name in names]
            self._source_roots.extend(path.parent for path in paths)
            asyncio.create_task(self._apply_sources(paths))

    def import_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择音乐文件夹")
        if folder:
            path = Path(folder)
            self._source_roots.append(path)
            asyncio.create_task(self._apply_sources([path]))

    async def _apply_sources(self, paths: list[Path]) -> None:
        sources = await scan_paths(paths, recursive=self.recursive_checkbox.isChecked())
        for source in sources:
            if source not in self._sources:
                self._sources.append(source)
        self._refresh_table()

    def _refresh_table(self) -> None:
        self.table.setRowCount(len(self._sources))
        for row, source in enumerate(self._sources):
            spec = find_format(source.suffix.lstrip("."))
            format_name = spec.name if spec else "未知格式"
            self.table.setItem(row, 0, QTableWidgetItem(source.name))
            self.table.setItem(row, 1, QTableWidgetItem(format_name))
            self.table.setItem(row, 2, QTableWidgetItem("等待处理"))
            self.table.setItem(row, 3, QTableWidgetItem("0%"))
            self.table.setItem(row, 4, QTableWidgetItem(""))

        self.progress.setMaximum(len(self._sources) or 1)
        self.progress.setValue(0)

    def start_processing(self) -> None:
        if not self._sources:
            return

        output_dir_text = self.output_edit.text().strip()
        if not output_dir_text:
            for row, source in enumerate(self._sources):
                self.table.setItem(row, 4, QTableWidgetItem("请先选择输出目录"))
            return

        output_dir = Path(output_dir_text)
        conflict_value = self.conflict_combo.currentData()
        policy = ConflictPolicy(conflict_value)

        async def progress(event: ProgressEvent) -> None:
            await asyncio.sleep(0)

        async def worker(task) -> None:
            source = task.source
            spec = find_format(source.suffix.lstrip("."))
            row = self._sources.index(source)
            self.table.setItem(row, 2, QTableWidgetItem("处理中"))
            self.table.setItem(row, 3, QTableWidgetItem("10%"))

            try:
                decoder = registry.get(source.suffix.lstrip("."))
                result = await decoder.decode(
                    source,
                    DecodeConfig(output_dir=output_dir, overwrite=policy == ConflictPolicy.OVERWRITE),
                    progress,
                )
                if result.output:
                    self.table.setItem(row, 2, QTableWidgetItem("成功"))
                    self.table.setItem(row, 4, QTableWidgetItem(str(result.output)))
                else:
                    self.table.setItem(row, 2, QTableWidgetItem("跳过"))
                    self.table.setItem(row, 4, QTableWidgetItem("; ".join(result.warnings)))
            except Exception as exc:
                message = str(exc)
                if spec is not None:
                    message = f"格式已收录，但 {spec.handler} 解码器尚未实现"
                self.table.setItem(row, 2, QTableWidgetItem("失败"))
                self.table.setItem(row, 4, QTableWidgetItem(message))

            self.table.setItem(row, 3, QTableWidgetItem("100%"))
            self.progress.setValue(min(self.progress.value() + 1, self.progress.maximum()))

        self._queue = TaskQueue(worker, concurrency=2)
        self._queue.start_batch()
        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        asyncio.create_task(self._run_queue())

    async def _run_queue(self) -> None:
        if self._queue is None:
            return
        await self._queue.run(self._sources)
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(False)

    def cancel_processing(self) -> None:
        if self._queue:
            self._queue.cancel_all()
        self.cancel_button.setEnabled(False)
