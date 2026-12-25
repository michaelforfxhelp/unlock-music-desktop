from pathlib import Path

import asyncio
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QFileDialog,
)

from unlock_music_desktop.core.queue import TaskQueue
from unlock_music_desktop.core.tasks import scan_paths
from unlock_music_desktop.formats.catalog import find_format


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Unlock Music")
        self.resize(980, 620)
        self._sources: list[Path] = []
        self._queue: TaskQueue | None = None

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

        top_layout = QHBoxLayout()
        top_layout.addWidget(self.file_button)
        top_layout.addWidget(self.folder_button)
        top_layout.addWidget(self.recursive_checkbox)
        top_layout.addStretch()
        top_layout.addWidget(self.start_button)
        top_layout.addWidget(self.cancel_button)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["文件", "格式", "状态", "进度", "错误"])
        self.table.horizontalHeader().setStretchLastSection(True)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)

        layout = QVBoxLayout()
        layout.addWidget(title)
        layout.addLayout(top_layout)
        layout.addWidget(self.table)
        layout.addWidget(self.progress)

        central_widget = QWidget()
        central_widget.setLayout(layout)
        self.setCentralWidget(central_widget)

        self.file_button.clicked.connect(self.import_files)
        self.folder_button.clicked.connect(self.import_folder)
        self.start_button.clicked.connect(self.start_processing)
        self.cancel_button.clicked.connect(self.cancel_processing)

    def import_files(self) -> None:
        names, _ = QFileDialog.getOpenFileNames(self, "选择音乐文件")
        if names:
            asyncio.create_task(self._apply_sources([Path(name) for name in names]))

    def import_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择音乐文件夹")
        if folder:
            asyncio.create_task(self._apply_sources([Path(folder)]))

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

        async def worker(task) -> None:
            source = task.source
            spec = find_format(source.suffix.lstrip("."))
            row = self._sources.index(source)
            self.table.setItem(row, 2, QTableWidgetItem("处理中"))
            self.table.setItem(row, 3, QTableWidgetItem("50%"))
            await asyncio.sleep(0)

            if spec is None:
                message = "不支持的文件格式"
                self.table.setItem(row, 2, QTableWidgetItem("失败"))
                self.table.setItem(row, 4, QTableWidgetItem(message))
            else:
                message = f"格式已收录，但 {spec.handler} 解码器尚未实现"
                self.table.setItem(row, 2, QTableWidgetItem("失败"))
                self.table.setItem(row, 4, QTableWidgetItem(message))

            self.table.setItem(row, 3, QTableWidgetItem("100%"))
            self.progress.setValue(min(self.progress.value() + 1, self.progress.maximum()))

        self._queue = TaskQueue(worker, concurrency=2)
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
