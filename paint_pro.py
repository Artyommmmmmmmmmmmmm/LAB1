
import sys
from collections import deque
from enum import Enum, auto

from PyQt5.QtCore import Qt, QPoint, QRect
from PyQt5.QtGui import QColor, QPainter, QPen, QPixmap, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog,
    QColorDialog, QInputDialog, QMessageBox,
    QAction, QToolBar, QLabel, QSpinBox
)


class Tool(Enum):
    BRUSH = auto()
    LINE = auto()
    RECT = auto()
    ELLIPSE = auto()
    FILL = auto()
    TEXT = auto()


DARK_THEME = """
QMainWindow, QWidget { background:#2b2b2b; color:white; }
QMenuBar, QMenu, QToolBar { background:#333333; color:white; }
QSpinBox { background:#444444; color:white; }
"""

LIGHT_THEME = ""


class Canvas(QWidget):
    def __init__(self):
        super().__init__()

        self.setMinimumSize(1200, 800)

        self.pixmap = QPixmap(1200, 800)
        self.pixmap.fill(Qt.white)

        self.tool = Tool.BRUSH
        self.color = QColor("black")
        self.line_width = 3

        self.drawing = False
        self.start_point = QPoint()
        self.end_point = QPoint()
        self.preview_pixmap = None

        self.history = []
        self.redo_stack = []

    def push_history(self):
        self.history.append(self.pixmap.copy())
        if len(self.history) > 50:
            self.history.pop(0)
        self.redo_stack.clear()

    def undo(self):
        if not self.history:
            return
        self.redo_stack.append(self.pixmap.copy())
        self.pixmap = self.history.pop()
        self.update()

    def redo(self):
        if not self.redo_stack:
            return
        self.history.append(self.pixmap.copy())
        self.pixmap = self.redo_stack.pop()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.pixmap)

        if self.drawing and self.tool in (Tool.LINE, Tool.RECT, Tool.ELLIPSE):
            p.drawPixmap(0, 0, self.preview_pixmap)
            p.setPen(QPen(self.color, self.line_width))
            rect = QRect(self.start_point, self.end_point)

            if self.tool == Tool.LINE:
                p.drawLine(self.start_point, self.end_point)
            elif self.tool == Tool.RECT:
                p.drawRect(rect)
            elif self.tool == Tool.ELLIPSE:
                p.drawEllipse(rect)

    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return

        pos = event.pos()

        if self.tool == Tool.FILL:
            self.push_history()
            self.flood_fill(pos)
            self.update()
            return

        if self.tool == Tool.TEXT:
            text, ok = QInputDialog.getText(self, "Текст", "Введите текст")
            if ok and text:
                self.push_history()
                painter = QPainter(self.pixmap)
                painter.setPen(QPen(self.color))
                font = QFont()
                font.setPointSize(max(8, self.line_width * 3))
                painter.setFont(font)
                painter.drawText(pos, text)
                painter.end()
                self.update()
            return

        self.push_history()

        self.drawing = True
        self.start_point = pos
        self.end_point = pos
        self.preview_pixmap = self.pixmap.copy()

    def mouseMoveEvent(self, event):
        if not self.drawing:
            return

        self.end_point = event.pos()

        if self.tool == Tool.BRUSH:
            painter = QPainter(self.pixmap)
            painter.setPen(QPen(self.color, self.line_width,
                                Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawLine(self.start_point, self.end_point)
            painter.end()
            self.start_point = self.end_point

        self.update()

    def mouseReleaseEvent(self, event):
        if not self.drawing:
            return

        if self.tool in (Tool.LINE, Tool.RECT, Tool.ELLIPSE):
            painter = QPainter(self.pixmap)
            painter.setPen(QPen(self.color, self.line_width))

            rect = QRect(self.start_point, self.end_point)

            if self.tool == Tool.LINE:
                painter.drawLine(self.start_point, self.end_point)
            elif self.tool == Tool.RECT:
                painter.drawRect(rect)
            elif self.tool == Tool.ELLIPSE:
                painter.drawEllipse(rect)

            painter.end()

        self.drawing = False
        self.update()

    def flood_fill(self, pos):
        img = self.pixmap.toImage()
        x, y = pos.x(), pos.y()

        target = img.pixelColor(x, y)
        replacement = self.color

        if target == replacement:
            return

        q = deque([(x, y)])

        while q:
            px, py = q.popleft()

            if px < 0 or py < 0 or px >= img.width() or py >= img.height():
                continue

            if img.pixelColor(px, py) != target:
                continue

            img.setPixelColor(px, py, replacement)

            q.append((px + 1, py))
            q.append((px - 1, py))
            q.append((px, py + 1))
            q.append((px, py - 1))

        self.pixmap = QPixmap.fromImage(img)

    def load_image(self, filename):
        pm = QPixmap(filename)
        if not pm.isNull():
            self.push_history()
            self.pixmap = pm.scaled(self.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self.update()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PyQt5 Paint Pro")
        self.resize(1400, 900)

        self.canvas = Canvas()
        self.setCentralWidget(self.canvas)

        self.create_actions()
        self.create_menus()
        self.create_toolbar()

        self.statusBar().showMessage("Готово")

    def create_actions(self):
        self.new_action = QAction("Создать", self)
        self.new_action.setShortcut("Ctrl+N")
        self.new_action.triggered.connect(self.new_file)

        self.open_action = QAction("Открыть", self)
        self.open_action.setShortcut("Ctrl+O")
        self.open_action.triggered.connect(self.open_file)

        self.save_action = QAction("Сохранить", self)
        self.save_action.setShortcut("Ctrl+S")
        self.save_action.triggered.connect(self.save_file)

        self.exit_action = QAction("Выход", self)
        self.exit_action.setShortcut("Ctrl+Q")
        self.exit_action.triggered.connect(self.close)

        self.undo_action = QAction("Отменить", self)
        self.undo_action.setShortcut("Ctrl+Z")
        self.undo_action.triggered.connect(self.canvas.undo)

        self.redo_action = QAction("Повторить", self)
        self.redo_action.setShortcut("Ctrl+Y")
        self.redo_action.triggered.connect(self.canvas.redo)

    def create_menus(self):
        mb = self.menuBar()

        file_menu = mb.addMenu("Файл")
        file_menu.addAction(self.new_action)
        file_menu.addAction(self.open_action)
        file_menu.addAction(self.save_action)
        file_menu.addSeparator()
        file_menu.addAction(self.exit_action)

        edit_menu = mb.addMenu("Правка")
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)

        view_menu = mb.addMenu("Вид")

        light = QAction("Светлая тема", self)
        dark = QAction("Тёмная тема", self)

        light.triggered.connect(lambda: QApplication.instance().setStyleSheet(LIGHT_THEME))
        dark.triggered.connect(lambda: QApplication.instance().setStyleSheet(DARK_THEME))

        view_menu.addAction(light)
        view_menu.addAction(dark)

    def create_toolbar(self):
        tb = QToolBar("Инструменты")
        self.addToolBar(tb)

        def add_tool(name, tool):
            act = QAction(name, self)
            act.triggered.connect(lambda _, t=tool: self.set_tool(t))
            tb.addAction(act)

        add_tool("Кисть(B)", Tool.BRUSH)
        add_tool("Линия(L)", Tool.LINE)
        add_tool("Прямоугольник(R)", Tool.RECT)
        add_tool("Эллипс(E)", Tool.ELLIPSE)
        add_tool("Заливка(F)", Tool.FILL)
        add_tool("Текст(T)", Tool.TEXT)

        color_action = QAction("Цвет", self)
        color_action.triggered.connect(self.choose_color)
        tb.addAction(color_action)

        tb.addWidget(QLabel("Размер"))
        self.size_box = QSpinBox()
        self.size_box.setRange(1, 100)
        self.size_box.setValue(3)
        self.size_box.valueChanged.connect(lambda v: setattr(self.canvas, "line_width", v))
        tb.addWidget(self.size_box)

    def set_tool(self, tool):
        self.canvas.tool = tool
        self.statusBar().showMessage(f"Инструмент: {tool.name}")

    def choose_color(self):
        color = QColorDialog.getColor(self.canvas.color, self)
        if color.isValid():
            self.canvas.color = color

    def new_file(self):
        self.canvas.push_history()
        self.canvas.pixmap.fill(Qt.white)
        self.canvas.update()

    def open_file(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Открыть", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if filename:
            self.canvas.load_image(filename)

    def save_file(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить", "", "PNG (*.png);;JPEG (*.jpg);;BMP (*.bmp)"
        )
        if filename:
            self.canvas.pixmap.save(filename)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())
