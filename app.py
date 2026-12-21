"""한결 PDF - 화면(GUI)

PySide6(LGPL-3.0)로 만든 윈도우 프로그램 화면입니다.
모든 처리는 내 컴퓨터 안에서만 이루어지고, 파일이 인터넷으로 나가지 않습니다.
"""
from __future__ import annotations

import multiprocessing
import os
import re
import sys
import time
import traceback
from typing import Callable, Optional

from PIL.ImageQt import ImageQt
from PySide6.QtCore import (QItemSelectionModel, QObject, QPoint, QRect, QSize, Qt,
                            QThread, QTimer, QUrl, Signal)
from PySide6.QtGui import (QAction, QColor, QCursor, QDesktopServices, QDrag, QFont, QIcon, QKeySequence,
                           QPainter, QPen, QPixmap, QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup,
                               QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
                               QFrame, QGridLayout, QHBoxLayout, QInputDialog,
                               QLabel, QLineEdit, QListView, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox,
                               QProgressBar, QPushButton, QRadioButton,
                               QSizePolicy, QSpinBox, QStackedWidget,
                               QVBoxLayout, QWidget)

import engine as E
import samtheme
import smooth

APP_NAME = "PDF"
APP_VERSION = "1.1.0"
PDF_EXT = (".pdf",)
IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp")


def resource_path(name: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


# ====================================================================== 색과 모양 (한결과 같은 밝은 바탕)
ACCENT = "#C2453B"   # 한결에서 이 프로그램의 색 (빨강)
STYLE = f"""
* {{ font-size: 14px; color: #2B302E; }}
QMainWindow, #root {{ background: #F3F4F1; }}
#sidebar {{ background: #FFFFFF; border-right: 1px solid #E1E3DD; }}
#brand {{ font-size: 20px; font-weight: 800; color: #2B302E; padding: 6px 4px; }}
#brandSub {{ color: #5C6360; font-size: 12px; padding: 0 4px 14px 4px; }}
#navBtn {{ text-align: left; padding: 11px 14px; border: none; border-radius: 10px;
          background: transparent; color: #4A524F; font-size: 15px; }}
#navBtn:hover {{ background: #F6F0EE; color: #2B302E; }}
#navBtn:checked {{ background: #FBE9E6; color: #2B302E; font-weight: 700;
                  border-left: 4px solid {ACCENT}; padding-left: 10px; }}
#navSection {{ color: #5C6360; font-size: 12px; padding: 14px 6px 4px 6px; }}
#pageTitle {{ font-size: 24px; font-weight: 800; color: #2B302E; }}
#pageDesc {{ color: #5C6360; font-size: 14px; }}
#card {{ background: #FFFFFF; border: 1px solid #E1E3DD; border-radius: 14px; }}
#cardTitle {{ font-weight: 700; color: #2B302E; font-size: 15px; }}
#hint {{ color: #5C6360; font-size: 13px; }}
QPushButton {{ background: #FFFFFF; border: 1px solid #D9DCD5; border-radius: 9px;
              padding: 8px 14px; color: #2B302E; min-height: 24px; }}
QPushButton:hover {{ background: #FBEFED; border-color: #D9B5B0; }}
QPushButton:pressed {{ background: #F3DEDB; }}
QPushButton:disabled {{ color: #9AA19E; background: #F3F4F1; border-color: #E1E3DD; }}
QPushButton#primary {{ background: {ACCENT}; border: none; color: #FFFFFF; font-weight: 800;
                      padding: 12px 26px; font-size: 15px; }}
QPushButton#primary:hover {{ background: #A93A31; }}
QPushButton#primary:disabled {{ background: #EBD3D0; color: #8A5F5A; }}
QPushButton#danger:hover {{ background: #FBE3E0; border-color: #D98A82; }}
QListWidget {{ background: #FFFFFF; border: 1px solid #E1E3DD; border-radius: 12px; padding: 6px;
              outline: none; }}
QListWidget::item {{ padding: 8px; border-radius: 8px; margin: 2px; }}
QListWidget::item:selected {{ background: #FBE9E6; border: 1px solid {ACCENT}; color: #2B302E; }}
QListWidget::item:hover {{ background: #F6F6F3; }}
QListWidget#pageGrid::item {{ padding: 4px; margin: 0px; color: #4A524F; }}
QListWidget#pageGrid::item:selected {{ background: #FBE9E6; border: 2px solid {ACCENT}; color: #2B302E; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{ background: #FFFFFF; border: 1px solid #D9DCD5;
              border-radius: 8px; padding: 7px 10px; min-height: 24px; selection-background-color: {ACCENT}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox QAbstractItemView {{ background: #FFFFFF; border: 1px solid #D9DCD5;
              selection-background-color: #FBE9E6; }}
QRadioButton, QCheckBox {{ spacing: 8px; padding: 4px 0; }}
QRadioButton::indicator, QCheckBox::indicator {{ width: 18px; height: 18px; }}
QRadioButton::indicator {{ border-radius: 10px; border: 2px solid #A3AAA6; background: #FFFFFF; }}
QRadioButton::indicator:checked {{ border: 2px solid {ACCENT};
    background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
                stop:0 {ACCENT}, stop:0.5 {ACCENT}, stop:0.6 #FFFFFF, stop:1 #FFFFFF); }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 0px; border: none; }}
QCheckBox::indicator {{ border-radius: 5px; border: 2px solid #A3AAA6; background: #FFFFFF; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; image: url(CHECK_PNG); }}
#statusBar {{ background: #FFFFFF; border-top: 1px solid #E1E3DD; }}
QProgressBar {{ background: #FFFFFF; border: 1px solid #E1E3DD; border-radius: 6px; height: 12px;
               text-align: center; font-size: 11px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 5px; }}
#dropZone {{ background: #FFFFFF; border: 2px dashed #CBD0C9; border-radius: 14px; }}
#dropZone[hover="true"] {{ border-color: {ACCENT}; background: #FDF1EF; }}
#dropTitle {{ font-size: 15px; font-weight: 700; color: #2B302E; }}
#levelCard {{ background: #FFFFFF; border: 1px solid #E1E3DD; border-radius: 12px; }}
#levelCard[on="true"] {{ border: 2px solid {ACCENT}; background: #FDF1EF; }}
#levelName {{ font-weight: 800; font-size: 16px; color: #2B302E; }}
#resultOk {{ color: #1E7A45; }}
#resultWarn {{ color: #9A5A08; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #CBD0C9; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: #FFFFFF; color: #2B302E; border: 1px solid #D9B5B0; padding: 6px; }}
QMessageBox, QInputDialog, QFileDialog {{ background: #FFFFFF; }}
"""


# ====================================================================== 백그라운드 작업
class Worker(QObject):
    progress = Signal(int, int, str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable, *args, **kwargs):
        super().__init__()
        self.fn, self.args, self.kwargs = fn, args, kwargs

    def run(self):
        try:
            result = self.fn(*self.args, progress=self._emit, **self.kwargs)
            self.done.emit(result)
        except E.PasswordRequired as e:
            self.failed.emit(f"암호가 맞지 않아요: {os.path.basename(str(e))}")
        except ValueError as e:
            self.failed.emit(str(e))
        except PermissionError:
            self.failed.emit("파일을 저장할 수 없어요. 같은 이름의 파일이 다른 프로그램에서 열려 있는지 확인해 주세요.")
        except Exception as e:  # noqa
            traceback.print_exc()
            self.failed.emit(f"처리 중 문제가 생겼어요.\n({type(e).__name__}: {e})")

    def _emit(self, cur, total, msg):
        self.progress.emit(cur, total, msg)


def _fmt_remaining(sec: float) -> str:
    if sec < 15:
        return "곧 끝나요"
    if sec < 60:
        return "1분 안에 끝나요"
    m = sec / 60
    if m < 60:
        return f"약 {int(round(m))}분 남음"
    return f"약 {int(m // 60)}시간 {int(round(m % 60))}분 남음"


class _BgJob(QObject):
    """MainWindow.run_bg 에서 쓰는 뒤쪽 작업 하나. 결과는 화면 쪽(메인)에서 받음."""

    def __init__(self, win, fn, args, kwargs, on_done):
        super().__init__(win)
        self.win, self.on_done = win, on_done
        self.thread = QThread(win)
        self.worker = Worker(fn, *args, **kwargs)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.done.connect(self._done, Qt.QueuedConnection)
        self.worker.failed.connect(self._failed, Qt.QueuedConnection)

    def start(self):
        self.thread.start()

    def _finish(self):
        self.thread.quit()
        self.thread.wait()
        self.worker.deleteLater()
        self.thread.deleteLater()
        self.win._bg_jobs.discard(self)
        self.deleteLater()

    def _done(self, result):
        self._finish()
        if self.on_done:
            self.on_done(result)

    def _failed(self, msg):
        self._finish()
        self.win.toast(msg, warn=True)


# ====================================================================== 공통 부품
def card(title: str = "", hint: str = "") -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    if title:
        t = QLabel(title)
        t.setObjectName("cardTitle")
        lay.addWidget(t)
    if hint:
        h = QLabel(hint)
        h.setObjectName("hint")
        h.setWordWrap(True)
        lay.addWidget(h)
    return f, lay


def primary(text: str) -> QPushButton:
    b = QPushButton(text)
    b.setObjectName("primary")
    b.setCursor(Qt.PointingHandCursor)
    return b


def btn(text: str, tip: str = "") -> QPushButton:
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if tip:
        b.setToolTip(tip)
    return b


class FileList(QListWidget):
    """파일을 끌어다 놓고, 끌어서 순서를 바꿀 수 있는 목록."""
    changed = Signal()

    def __init__(self, exts: tuple[str, ...], window: "MainWindow", show_pages=True):
        super().__init__()
        self.exts, self.win, self.show_pages = exts, window, show_pages
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setAcceptDrops(True)
        self.setMinimumHeight(220)
        self.model().rowsMoved.connect(lambda *a: self._renumber())
        self._placeholder = QLabel("여기로 파일을 끌어다 놓으세요\n(또는 아래 '파일 추가' 버튼)", self)
        self._placeholder.setAlignment(Qt.AlignCenter)
        self._placeholder.setObjectName("hint")
        self._placeholder.setAttribute(Qt.WA_TransparentForMouseEvents)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._placeholder.setGeometry(self.viewport().geometry())

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragMoveEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in e.mimeData().urls()]
            self.add_paths(_expand(paths, self.exts))
            e.acceptProposedAction()
        else:
            super().dropEvent(e)
            self._renumber()

    def add_paths(self, paths: list[str]):
        skipped = [os.path.basename(p) for p in paths if not p.lower().endswith(self.exts)]
        paths = [p for p in paths if p.lower().endswith(self.exts)]
        if skipped:
            self.win.toast("추가하지 못한 파일: " + ", ".join(skipped[:5]), warn=True)
        if not paths:
            return
        self.win.last_dir = os.path.dirname(paths[0])
        new_items = []
        for p in paths:
            it = QListWidgetItem()
            it.setData(Qt.UserRole, p)
            it.setToolTip(p)
            if self.show_pages:
                # 일단 목록에 바로 보여 주고, 확인은 뒤에서
                it.setData(Qt.UserRole + 1, "⏳ 파일 확인 중…")
                it.setData(Qt.UserRole + 2, False)
            else:
                it.setData(Qt.UserRole + 1, E.human_size(os.path.getsize(p)))
                it.setData(Qt.UserRole + 2, True)
            self.addItem(it)
            new_items.append(it)
        self._renumber()
        if self.show_pages:
            self.win.run_bg(E.inspect_many, paths, on_done=lambda infos: self._inspected(new_items, infos))

    def _inspected(self, items, infos):
        bad = []
        for it, info in zip(items, infos):
            if self.row(it) < 0:  # 그사이 목록에서 뺀 경우
                continue
            p = info["path"]
            pages = info["pages"]
            if info["error"]:
                bad.append(os.path.basename(p))
                self.takeItem(self.row(it))
                continue
            if info["needs_password"]:
                if not self.win.ensure_password(p, needs=True):
                    self.takeItem(self.row(it))
                    continue
                pages = E.page_count(p, self.win.passwords.get(p))
            text = f"{pages}쪽 · {E.human_size(info['size'])}"
            if info["encrypted"]:
                text += " · 🔒"
            it.setData(Qt.UserRole + 1, text)
            it.setData(Qt.UserRole + 2, True)
        if bad:
            self.win.toast("열 수 없는 PDF라 뺐어요: " + ", ".join(bad[:5]), warn=True)
        self._renumber()

    def ready(self) -> bool:
        return all(self.item(i).data(Qt.UserRole + 2) for i in range(self.count()))

    def _renumber(self):
        for i in range(self.count()):
            it = self.item(i)
            p = it.data(Qt.UserRole)
            it.setText(f"{i + 1}.  {os.path.basename(p)}      —  {it.data(Qt.UserRole + 1)}")
        self._placeholder.setVisible(self.count() == 0)
        self.changed.emit()

    def paths(self) -> list[str]:
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]

    def move_selected(self, delta: int):
        rows = sorted(self.row(i) for i in self.selectedItems())
        if not rows:
            return
        if delta < 0 and rows[0] == 0 or delta > 0 and rows[-1] == self.count() - 1:
            return
        order = rows if delta < 0 else list(reversed(rows))
        for r in order:
            it = self.takeItem(r)
            self.insertItem(r + delta, it)
        self.clearSelection()
        for r in rows:
            self.item(r + delta).setSelected(True)
        self._renumber()

    def remove_selected(self):
        for it in self.selectedItems():
            self.takeItem(self.row(it))
        self._renumber()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Delete:
            self.remove_selected()
        else:
            super().keyPressEvent(e)


def _expand(paths: list[str], exts) -> list[str]:
    """폴더를 끌어다 놓으면 그 안의 파일들을 이름순으로 추가."""
    out = []
    for p in paths:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                fp = os.path.join(p, name)
                if os.path.isfile(fp) and name.lower().endswith(exts):
                    out.append(fp)
        else:
            out.append(p)
    return out


def file_list_panel(fl: FileList, add_text: str, filter_text: str, window: "MainWindow") -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.addWidget(fl, 1)
    row = QHBoxLayout()
    b_add = btn(add_text)
    b_up = btn("▲ 위로", "선택한 파일을 앞으로")
    b_down = btn("▼ 아래로", "선택한 파일을 뒤로")
    b_del = btn("빼기", "선택한 파일을 목록에서 빼기 (Delete 키)")
    b_del.setObjectName("danger")
    b_clear = btn("모두 비우기")
    b_clear.setObjectName("danger")
    b_add.clicked.connect(lambda: fl.add_paths(
        QFileDialog.getOpenFileNames(window, add_text, window.last_dir, filter_text)[0]))
    b_up.clicked.connect(lambda: fl.move_selected(-1))
    b_down.clicked.connect(lambda: fl.move_selected(1))
    b_del.clicked.connect(fl.remove_selected)
    b_clear.clicked.connect(lambda: (fl.clear(), fl._renumber()))
    for b in (b_add, b_up, b_down, b_del):
        row.addWidget(b)
    row.addStretch(1)
    row.addWidget(b_clear)
    lay.addLayout(row)
    return w


class DropZone(QFrame):
    """파일 하나를 고르는 칸 (끌어다 놓기 또는 클릭)."""
    picked = Signal(str)

    def __init__(self, window: "MainWindow", exts=PDF_EXT, text="PDF 파일 하나를 여기로 끌어다 놓으세요"):
        super().__init__()
        self.win, self.exts = window, exts
        self.path: Optional[str] = None
        self.n_pages = 0
        self.encrypted = False
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(110)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        self.title = QLabel(text)
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.sub = QLabel("또는 여기를 눌러 파일 선택")
        self.sub.setObjectName("hint")
        self.sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.title)
        lay.addWidget(self.sub)
        self._default = text

    def _set_hover(self, on: bool):
        self.setProperty("hover", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._set_hover(True)

    def dragLeaveEvent(self, e):
        self._set_hover(False)

    def dropEvent(self, e):
        self._set_hover(False)
        paths = [u.toLocalFile() for u in e.mimeData().urls()]
        if paths:
            self.set_path(paths[0])

    def mousePressEvent(self, e):
        f = "PDF 파일 (*.pdf)" if self.exts == PDF_EXT else "모든 파일 (*.*)"
        p, _ = QFileDialog.getOpenFileName(self, "파일 선택", self.win.last_dir, f)
        if p:
            self.set_path(p)

    def set_path(self, p: str):
        if not p.lower().endswith(self.exts):
            self.win.toast("PDF 파일만 넣을 수 있어요.", warn=True)
            return
        self.title.setText(f"⏳  {os.path.basename(p)}")
        self.sub.setText("파일 확인 중… 큰 파일은 몇 초 걸릴 수 있어요")
        self.win.run_bg(E.inspect_many, [p], on_done=lambda infos: self._inspected(infos[0]))

    def _inspected(self, info: dict):
        p = info["path"]
        if info["error"]:
            self._reset()
            self.win.toast("이 PDF는 열 수 없어요. 파일이 손상됐을 수 있어요.", warn=True)
            return
        n = info["pages"]
        if info["needs_password"]:
            if not self.win.ensure_password(p, needs=True):
                self._reset()
                return
            n = E.page_count(p, self.win.passwords.get(p))
        self.path, self.n_pages, self.encrypted = p, n, info["encrypted"]
        self.win.last_dir = os.path.dirname(p)
        lock = "  🔒" if self.encrypted else ""
        self.title.setText(f"📄  {os.path.basename(p)}{lock}")
        self.sub.setText(f"{n}쪽 · {E.human_size(info['size'])}   (다른 파일로 바꾸려면 다시 끌어다 놓거나 클릭)")
        self.picked.emit(p)

    def _reset(self):
        if self.path:  # 이전에 고른 파일로 되돌리기
            lock = "  🔒" if self.encrypted else ""
            self.title.setText(f"📄  {os.path.basename(self.path)}{lock}")
            self.sub.setText(f"{self.n_pages}쪽 · {E.human_size(os.path.getsize(self.path))}")
        else:
            self.title.setText(self._default)
            self.sub.setText("또는 여기를 눌러 파일 선택")

    def pages(self) -> int:
        return self.n_pages if self.path else 0


def page_header(title: str, desc: str) -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 6)
    lay.setSpacing(4)
    t = QLabel(title)
    t.setObjectName("pageTitle")
    d = QLabel(desc)
    d.setObjectName("pageDesc")
    d.setWordWrap(True)
    lay.addWidget(t)
    lay.addWidget(d)
    return w


def base_page(title: str, desc: str) -> tuple[QWidget, QVBoxLayout]:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(30, 26, 30, 20)
    lay.setSpacing(14)
    lay.addWidget(page_header(title, desc))
    return w, lay


def default_out(src: str, suffix: str, ext: str = ".pdf") -> str:
    stem = os.path.splitext(src)[0]
    return E._unique(f"{stem}_{suffix}{ext}")


# ====================================================================== 1. 합치기
class MergePage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("PDF 합치기", "여러 PDF를 하나로 이어 붙여요. 목록에서 끌어서 순서를 바꿀 수 있어요.")
        self.setLayout(lay)
        self.fl = FileList(PDF_EXT, win)
        c, cl = card()
        cl.addWidget(file_list_panel(self.fl, "PDF 추가", "PDF 파일 (*.pdf)", win))
        lay.addWidget(c, 1)
        row = QHBoxLayout()
        self.summary = QLabel("")
        self.summary.setObjectName("hint")
        row.addWidget(self.summary)
        row.addStretch(1)
        self.go = primary("합쳐서 저장하기")
        row.addWidget(self.go)
        lay.addLayout(row)
        self.fl.changed.connect(self.update_summary)
        self.go.clicked.connect(self.run)
        self.update_summary()

    def update_summary(self):
        n = self.fl.count()
        self.go.setEnabled(n >= 2 and self.fl.ready())
        self.summary.setText(f"파일 {n}개" + ("" if n >= 2 else "  ·  2개 이상 넣어 주세요"))

    def run(self):
        paths = self.fl.paths()
        out, _ = QFileDialog.getSaveFileName(self, "저장할 곳", default_out(paths[0], "합침"), "PDF (*.pdf)")
        if not out:
            return
        self.win.start(E.merge, paths, out, passwords=self.win.passwords,
                       on_done=lambda r: self.win.finished(f"합치기 완료! {E.page_count(r)}쪽짜리 PDF를 만들었어요.", r))


# ====================================================================== 2. 페이지 편집
class PageGrid(QListWidget):
    files_dropped = Signal(list)
    pages_moved = Signal()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            super().dragEnterEvent(e)

    # 끌어 옮기기: 한결의 타일과 똑같이, 놓으면 들어갈 자리의 쪽에 테두리를 보여 주고 그 자리로 옮긴다.
    def place_at(self, pos) -> int:
        """pos에서 놓으면 들어갈 자리의 쪽 번호(0부터). 쪽 사이 틈이나 빈 곳이면 같은 줄에서 가장 가까운 쪽."""
        def gap(v, lo, hi):
            return lo - v if v < lo else v - hi if v > hi else 0
        best, at = None, -1
        for i in range(self.count()):
            r = self.visualRect(self.indexFromItem(self.item(i)))
            # 가로로 누운 쪽은 그림이 낮다. 줄을 찾을 때는 높이를 칸 높이로 똑같이 본다
            far = (gap(pos.y(), r.top(), r.top() + self.gridSize().height() - 1), gap(pos.x(), r.left(), r.right()))
            if best is None or far < best:
                best, at = far, i
        return at

    def move_to(self, target: int) -> bool:
        """고른 쪽들을 target 자리로. 뒤로 옮길 때는 그 쪽 뒤, 앞으로 옮길 때는 그 쪽 앞이어야 놓은 자리에 들어간다."""
        rows = sorted(self.row(i) for i in self.selectedItems())
        if not rows or target < 0 or target in rows:
            return False
        spot = self.item(target)
        forward = rows[0] < target
        taken = [self.takeItem(r) for r in reversed(rows)][::-1]
        at = self.row(spot) + (1 if forward else 0)
        for k, it in enumerate(taken):
            self.insertItem(at + k, it)
        self.clearSelection()
        for it in taken:
            it.setSelected(True)
        self.setCurrentItem(taken[0], QItemSelectionModel.NoUpdate)
        return True

    def show_place(self, row: int):
        row = -1 if row >= 0 and self.item(row).isSelected() else row
        if row != self._place:
            self._place = row
            self.viewport().update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if not 0 <= self._place < self.count():
            return
        r = self.visualRect(self.indexFromItem(self.item(self._place))).adjusted(-5, 1, 5, 2)
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        fill = QColor(ACCENT)
        fill.setAlpha(38)
        p.setBrush(fill)
        p.setPen(QPen(QColor(ACCENT), 3))
        p.drawRoundedRect(r, 9, 9)

    def startDrag(self, actions):
        """끌고 다니는 그림은 작고 비치게 해서 놓을 자리가 가려지지 않게 한다."""
        items = self.selectedItems()
        if not items:
            return
        first = min(items, key=self.row)
        pic = first.icon().pixmap(QSize(84, 84))
        n = len(items)
        ghost = QPixmap(pic.width() + 14, pic.height() + 14)
        ghost.fill(Qt.transparent)
        p = QPainter(ghost)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(0.75)
        p.drawPixmap(0, 14, pic)
        p.setOpacity(1)
        p.setPen(QPen(QColor(ACCENT), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(0, 14, pic.width() - 1, pic.height() - 1)
        if n > 1:      # 여러 쪽이면 몇 쪽인지
            p.setBrush(QColor(ACCENT))
            dot = QRect(ghost.width() - 28, 0, 27, 27)
            p.drawEllipse(dot)
            p.setPen(Qt.white)
            p.drawText(dot, Qt.AlignCenter, str(n))
        p.end()
        drag = QDrag(self)
        drag.setMimeData(self.model().mimeData(self.selectedIndexes()))
        drag.setPixmap(ghost)
        drag.setHotSpot(QPoint(-10, -6))
        self._wheel.start()
        drag.exec(Qt.MoveAction)
        self._wheel.stop()
        self.show_place(-1)

    def _edge_scroll(self):
        """끌다가 위나 아래 끝에 가면 저절로 넘긴다."""
        y = self.viewport().mapFromGlobal(QCursor.pos()).y()
        h = self.viewport().height()
        bar = self.verticalScrollBar()
        if -40 < y < 36:
            bar.setValue(bar.value() - 24)
        elif h - 36 < y < h + 40:
            bar.setValue(bar.value() + 24)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls() or e.source() is self:
            e.setDropAction(Qt.MoveAction if e.source() is self else Qt.CopyAction)
            e.accept()
            if e.source() is self:
                self.show_place(self.place_at(e.position().toPoint()))
        else:
            e.ignore()

    def dragLeaveEvent(self, e):
        self.show_place(-1)
        super().dragLeaveEvent(e)

    def dropEvent(self, e):
        if e.mimeData().hasUrls():
            ps = [u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile().lower().endswith(".pdf")]
            if ps:
                self.files_dropped.emit(ps)
            e.acceptProposedAction()
        elif e.source() is self:
            target = self.place_at(e.position().toPoint())
            self.show_place(-1)
            bar = self.verticalScrollBar()
            seen = bar.value()
            if self.move_to(target):
                self.pages_moved.emit()

            def settle():      # 옮긴 뒤에도 보던 곳 그대로
                self.doItemsLayout()
                bar.setValue(seen)
            settle()
            QTimer.singleShot(0, settle)
            e.setDropAction(Qt.IgnoreAction)
            e.accept()
        else:
            e.ignore()

    def __init__(self):
        super().__init__()
        self._place = -1                       # 지금 놓으면 들어갈 자리 (-1이면 표시 없음)
        self._wheel = QTimer(self, interval=40)
        self._wheel.timeout.connect(self._edge_scroll)
        self.setObjectName("pageGrid")
        self.setViewMode(QListView.IconMode)
        self.setIconSize(QSize(150, 150))
        self.setGridSize(QSize(178, 210))
        self.setResizeMode(QListView.Adjust)
        self.setMovement(QListView.Snap)
        self.setWrapping(True)
        self.setFlow(QListView.LeftToRight)
        self.setSpacing(6)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setWordWrap(True)


class OrganizePage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("페이지 편집 (순서 · 회전 · 삭제)",
                           "쪽을 끌어서 순서를 바꾸고, 돌리거나 지울 수 있어요. 여러 PDF를 열면 쪽을 섞어서 하나로 만들 수도 있어요. "
                           "Ctrl·Shift 키로 여러 쪽을 한꺼번에 고를 수 있어요.")
        self.setLayout(lay)

        bar = QHBoxLayout()
        self.b_open = btn("PDF 열기", "새로 열기 (지금 화면을 비우고)")
        self.b_add = btn("+ 다른 PDF 쪽 추가", "다른 PDF의 쪽을 뒤에 이어 붙이기")
        self.b_left = btn("⟲ 왼쪽으로 돌리기")
        self.b_right = btn("⟳ 오른쪽으로 돌리기")
        self.b_del = btn("선택한 쪽 삭제")
        self.b_del.setObjectName("danger")
        self.b_front = btn("◀ 앞으로")
        self.b_back = btn("뒤로 ▶")
        for b in (self.b_open, self.b_add):
            bar.addWidget(b)
        bar.addSpacing(16)
        for b in (self.b_left, self.b_right, self.b_front, self.b_back, self.b_del):
            bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)

        self.stack = QStackedWidget()
        self.drop = DropZone(win, text="편집할 PDF를 여기로 끌어다 놓으세요")
        self.drop.picked.connect(lambda p: self.load([p], replace=True))
        self.grid = PageGrid()
        self.grid.setAcceptDrops(True)
        self.grid.files_dropped.connect(lambda ps: self.load(ps, replace=False))
        self.grid.pages_moved.connect(self.relabel)
        self.stack.addWidget(self.drop)
        self.stack.addWidget(self.grid)
        lay.addWidget(self.stack, 1)

        # 쪽 번호를 원하는 순서대로 입력해 바로 저장
        qrow = QHBoxLayout()
        qlab = QLabel("쪽 번호로 골라 저장:")
        qlab.setObjectName("cardTitle")
        self.order_input = QLineEdit()
        self.order_input.setPlaceholderText("예: 7, 2, 3   또는   5-7, 1")
        self.b_order = btn("이 순서로 저장")
        self.order_info = QLabel("")
        self.order_info.setObjectName("hint")
        self.order_info.setMinimumWidth(260)
        qrow.addWidget(qlab)
        qrow.addWidget(self.order_input, 1)
        qrow.addWidget(self.order_info)
        qrow.addWidget(self.b_order)
        lay.addLayout(qrow)

        row = QHBoxLayout()
        self.summary = QLabel("")
        self.summary.setObjectName("hint")
        row.addWidget(self.summary)
        row.addStretch(1)
        self.b_extract = btn("선택한 쪽만 따로 저장")
        self.go = primary("편집한 대로 저장하기")
        row.addWidget(self.b_extract)
        row.addWidget(self.go)
        lay.addLayout(row)

        self.b_open.clicked.connect(lambda: self.pick(replace=True))
        self.b_add.clicked.connect(lambda: self.pick(replace=False))
        self.b_left.clicked.connect(lambda: self.rotate(-90))
        self.b_right.clicked.connect(lambda: self.rotate(90))
        self.b_del.clicked.connect(self.delete)
        self.b_front.clicked.connect(lambda: self.move(-1))
        self.b_back.clicked.connect(lambda: self.move(1))
        self.go.clicked.connect(lambda: self.save(only_selected=False))
        self.b_extract.clicked.connect(lambda: self.save(only_selected=True))
        self.grid.itemSelectionChanged.connect(self.update_buttons)
        self.order_input.textChanged.connect(self.check_order)
        self.order_input.returnPressed.connect(self.save_order)
        self.b_order.clicked.connect(self.save_order)
        del_act = QAction(self)
        del_act.setShortcut(QKeySequence.Delete)
        del_act.triggered.connect(self.delete)
        self.grid.addAction(del_act)
        self.first_path: Optional[str] = None
        self.update_buttons()

    def pick(self, replace: bool):
        ps, _ = QFileDialog.getOpenFileNames(self, "PDF 선택", self.win.last_dir, "PDF 파일 (*.pdf)")
        if ps:
            self.load(ps, replace)

    def load(self, paths: list[str], replace: bool):
        self.win.run_bg(E.inspect_many, paths, on_done=lambda infos: self._load_checked(infos, replace))

    def _load_checked(self, infos, replace: bool):
        good = []
        for info in infos:
            p = info["path"]
            if info["error"]:
                self.win.toast(f"열 수 없는 PDF예요: {os.path.basename(p)}", warn=True)
                continue
            if info["needs_password"] and not self.win.ensure_password(p, needs=True):
                continue
            good.append(p)
        if not good:
            return
        if replace:
            self.grid.clear()
            self.first_path = good[0]
        elif self.first_path is None:
            self.first_path = good[0]
        self.win.last_dir = os.path.dirname(good[0])

        def job(progress=None):
            out = []
            for p in good:
                thumbs = E.render_thumbnails(p, 300, self.win.passwords.get(p), progress)
                out.append((p, [ImageQt(t.convert("RGB")).copy() for t in thumbs]))
            return out

        self.win.start(job, on_done=self._add_thumbs, quiet=True)

    def _add_thumbs(self, result):
        multi = len({p for p, _ in result} | self._sources()) > 1
        for p, imgs in result:
            name = os.path.splitext(os.path.basename(p))[0]
            for i, qimg in enumerate(imgs):
                it = QListWidgetItem()
                it.setData(Qt.UserRole, E.PageRef(p, i, 0))
                it.setData(Qt.UserRole + 1, QPixmap.fromImage(qimg))
                it.setData(Qt.UserRole + 2, name)
                it.setTextAlignment(Qt.AlignHCenter | Qt.AlignTop)
                self.grid.addItem(it)
        self.stack.setCurrentIndex(1)
        self.relabel()
        self.win.toast(f"{self.grid.count()}쪽을 불러왔어요. 끌어서 순서를 바꿔 보세요.")

    def _sources(self) -> set:
        return {self.grid.item(i).data(Qt.UserRole).path for i in range(self.grid.count())}

    def relabel(self):
        multi = len(self._sources()) > 1
        for i in range(self.grid.count()):
            it = self.grid.item(i)
            ref: E.PageRef = it.data(Qt.UserRole)
            pm: QPixmap = it.data(Qt.UserRole + 1)
            if ref.rotate % 360:
                pm = pm.transformed(QTransform().rotate(ref.rotate), Qt.SmoothTransformation)
            dpr = self.grid.devicePixelRatioF()   # 보여 줄 크기로 한 번만 줄여 둔다 (스크롤이 가벼워짐)
            side = int(self.grid.iconSize().width() * dpr)
            pm = pm.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(dpr)
            ic = QIcon(pm)
            ic.addPixmap(pm, QIcon.Selected)  # 선택해도 파랗게 덮이지 않게
            it.setIcon(ic)
            label = f"{i + 1}"
            if multi:
                nm = it.data(Qt.UserRole + 2)
                label += f"\n{nm[:12]}…p{ref.index + 1}" if len(nm) > 12 else f"\n{nm} p{ref.index + 1}"
            it.setText(label)
        self.update_buttons()

    def update_buttons(self):
        n = self.grid.count()
        sel = len(self.grid.selectedItems())
        for b in (self.b_left, self.b_right, self.b_del, self.b_front, self.b_back, self.b_extract):
            b.setEnabled(sel > 0)
        self.go.setEnabled(n > 0)
        self.b_add.setEnabled(n > 0)
        self.order_input.setEnabled(n > 0)
        self.check_order()
        if n:
            self.summary.setText(f"전체 {n}쪽" + (f"  ·  {sel}쪽 선택됨" if sel else "  ·  쪽을 눌러 선택하세요"))
        else:
            self.summary.setText("")
            self.stack.setCurrentIndex(0)

    def rotate(self, deg: int):
        for it in self.grid.selectedItems():
            ref: E.PageRef = it.data(Qt.UserRole)
            it.setData(Qt.UserRole, E.PageRef(ref.path, ref.index, (ref.rotate + deg) % 360))
        self.relabel()

    def delete(self):
        sel = self.grid.selectedItems()
        if not sel:
            return
        for it in sel:
            self.grid.takeItem(self.grid.row(it))
        self.relabel()

    def move(self, delta: int):
        rows = sorted(self.grid.row(i) for i in self.grid.selectedItems())
        if not rows or (delta < 0 and rows[0] == 0) or (delta > 0 and rows[-1] == self.grid.count() - 1):
            return
        for r in (rows if delta < 0 else reversed(rows)):
            it = self.grid.takeItem(r)
            self.grid.insertItem(r + delta, it)
        self.grid.clearSelection()
        for r in rows:
            self.grid.item(r + delta).setSelected(True)
        self.relabel()

    def _order_rows(self) -> list[int]:
        return [i for g in E.parse_ranges(self.order_input.text(), self.grid.count()) for i in g]

    def check_order(self, *a):
        text = self.order_input.text().strip()
        if not text or self.grid.count() == 0:
            self.order_info.setText("")
            self.b_order.setEnabled(False)
            return
        try:
            rows = self._order_rows()
            shown = " → ".join(str(r + 1) for r in rows[:12]) + (" …" if len(rows) > 12 else "")
            self.order_info.setStyleSheet("color: #1E7A45;")
            self.order_info.setText(f"{shown}  ({len(rows)}쪽)")
            self.b_order.setEnabled(True)
        except ValueError as e:
            self.order_info.setStyleSheet("color: #9A5A08;")
            self.order_info.setText(str(e).replace(" 예: 1-3, 5, 7-9", " 예: 7, 2, 3"))
            self.b_order.setEnabled(False)

    def save_order(self):
        if not self.b_order.isEnabled():
            return
        rows = self._order_rows()
        refs = [self.grid.item(r).data(Qt.UserRole) for r in rows]
        out, _ = QFileDialog.getSaveFileName(self, "저장할 곳", default_out(self.first_path, "골라냄"), "PDF (*.pdf)")
        if not out:
            return
        self.win.start(E.build_pdf, refs, out, passwords=self.win.passwords,
                       on_done=lambda r: self.win.finished(f"저장 완료! {len(refs)}쪽을 입력한 순서대로 저장했어요.", r))

    def save(self, only_selected: bool):
        items = self.grid.selectedItems() if only_selected else [self.grid.item(i) for i in range(self.grid.count())]
        if only_selected:
            items.sort(key=self.grid.row)
        refs = [it.data(Qt.UserRole) for it in items]
        if not refs:
            return
        out, _ = QFileDialog.getSaveFileName(
            self, "저장할 곳", default_out(self.first_path, "선택쪽" if only_selected else "편집"), "PDF (*.pdf)")
        if not out:
            return
        self.win.start(E.build_pdf, refs, out, passwords=self.win.passwords,
                       on_done=lambda r: self.win.finished(f"저장 완료! {len(refs)}쪽짜리 PDF를 만들었어요.", r))


# ====================================================================== 3. 나누기
class SplitPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("PDF 나누기", "PDF 하나를 여러 파일로 나눠요. 결과는 원본 옆에 새 폴더로 저장돼요.")
        self.setLayout(lay)
        self.drop = DropZone(win)
        lay.addWidget(self.drop)

        c, cl = card("어떻게 나눌까요?")
        self.r_each = QRadioButton("한 쪽씩 모두 낱장으로")
        self.r_every = QRadioButton("정해진 쪽 수마다 나누기")
        self.r_ranges = QRadioButton("원하는 범위대로 나누기")
        self.r_each.setChecked(True)
        grp = QButtonGroup(self)
        for r in (self.r_each, self.r_every, self.r_ranges):
            grp.addButton(r)
        cl.addWidget(self.r_each)
        h = QHBoxLayout()
        h.addWidget(self.r_every)
        self.every = QSpinBox()
        self.every.setRange(1, 9999)
        self.every.setValue(2)
        self.every.setSuffix(" 쪽씩")
        h.addWidget(self.every)
        h.addStretch(1)
        cl.addLayout(h)
        h2 = QHBoxLayout()
        h2.addWidget(self.r_ranges)
        self.ranges = QLineEdit()
        self.ranges.setPlaceholderText("예: 1-3, 4-6, 7-  (파일 3개가 생겨요)")
        h2.addWidget(self.ranges, 1)
        cl.addLayout(h2)
        tip = QLabel("범위 입력 방법:  '1-3' = 1~3쪽,  '5' = 5쪽만,  '7-' = 7쪽부터 끝까지.  쉼표(,)로 구분한 묶음마다 파일이 하나씩 생겨요.\n"
                     "특정 쪽만 뽑아 한 파일로 만들고 싶다면 '페이지 편집' 메뉴의 '선택한 쪽만 따로 저장'을 쓰면 편해요.")
        tip.setObjectName("hint")
        tip.setWordWrap(True)
        cl.addWidget(tip)
        self.preview = QLabel("")
        self.preview.setObjectName("resultOk")
        cl.addWidget(self.preview)
        lay.addWidget(c)
        lay.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.go = primary("나누기")
        row.addWidget(self.go)
        lay.addLayout(row)

        for s in (self.r_each.toggled, self.r_every.toggled, self.r_ranges.toggled,
                  self.every.valueChanged, self.ranges.textChanged, self.drop.picked):
            s.connect(self.update_preview)
        self.ranges.textEdited.connect(lambda: self.r_ranges.setChecked(True))
        self.every.valueChanged.connect(lambda: self.r_every.setChecked(True))
        self.go.clicked.connect(self.run)
        self.update_preview()

    def mode(self):
        if self.r_each.isChecked():
            return "each", ""
        if self.r_every.isChecked():
            return "every", self.every.value()
        return "ranges", self.ranges.text()

    def update_preview(self, *a):
        if not self.drop.path:
            self.preview.setText("")
            self.go.setEnabled(False)
            return
        total = self.drop.pages()
        m, v = self.mode()
        try:
            if m == "each":
                n = total
            elif m == "every":
                n = -(-total // int(v))
            else:
                if not v.strip():
                    self.preview.setText("")
                    self.go.setEnabled(False)
                    return
                n = len(E.parse_ranges(v, total))
            self.preview.setObjectName("resultOk")
            self.preview.setText(f"→ 파일 {n}개가 만들어져요.")
            self.go.setEnabled(True)
        except ValueError as e:
            self.preview.setObjectName("resultWarn")
            self.preview.setText(str(e))
            self.go.setEnabled(False)
        self.preview.style().unpolish(self.preview)
        self.preview.style().polish(self.preview)

    def run(self):
        p = self.drop.path
        out_dir = E._unique(os.path.splitext(p)[0] + "_나눔")
        m, v = self.mode()
        self.win.start(E.split, p, out_dir, m, v, password=self.win.passwords.get(p),
                       on_done=lambda r: self.win.finished(f"나누기 완료! 파일 {len(r)}개를 '{os.path.basename(out_dir)}' 폴더에 저장했어요.", r[0]))


# ====================================================================== 4. 압축
class LevelCard(QFrame):
    clicked = Signal(str)

    def __init__(self, name: str, desc: str, badge: str = ""):
        super().__init__()
        self.name = name
        self.setObjectName("levelCard")
        self.setCursor(Qt.PointingHandCursor)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        t = QLabel(name + (f"   {badge}" if badge else ""))
        t.setObjectName("levelName")
        d = QLabel(desc)
        d.setObjectName("hint")
        d.setWordWrap(True)
        lay.addWidget(t)
        lay.addWidget(d)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

    def set_on(self, on: bool):
        self.setProperty("on", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, e):
        self.clicked.emit(self.name)


class CompressPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("PDF 압축 (용량 줄이기)",
                           "PDF 속 사진·스캔 이미지를 줄여 용량을 낮춰요. 여러 파일을 한꺼번에 넣을 수 있고, 결과는 원본 옆에 '_압축'이 붙어 저장돼요. 원본은 그대로 남아요.")
        self.setLayout(lay)
        self.fl = FileList(PDF_EXT, win)
        self.fl.setMinimumHeight(150)
        c, cl = card()
        cl.addWidget(file_list_panel(self.fl, "PDF 추가", "PDF 파일 (*.pdf)", win))
        lay.addWidget(c, 1)

        c2, cl2 = card("압축 단계")
        levels = QHBoxLayout()
        self.cards = {
            "약하게": LevelCard("약하게", "화질을 거의 그대로 두고 조금만 줄여요. 고화질 인쇄용."),
            "보통": LevelCard("보통", "화면으로 보거나 일반 인쇄에 충분한 화질. 대부분 이걸로 충분해요.", "추천"),
            "강하게": LevelCard("강하게", "용량을 최대한 줄여요. 사진이 조금 흐려질 수 있어요."),
        }
        for cd in self.cards.values():
            cd.clicked.connect(self.set_level)
            levels.addWidget(cd)
        cl2.addLayout(levels)
        h = QHBoxLayout()
        self.target_on = QCheckBox("목표 용량에 맞추기:")
        self.target = QDoubleSpinBox()
        self.target.setRange(0.1, 2000)
        self.target.setValue(10)
        self.target.setDecimals(1)
        self.target.setSuffix(" MB 이하")
        h.addWidget(self.target_on)
        h.addWidget(self.target)
        hint = QLabel("← 메일 첨부·사이트 업로드에 용량 제한이 있을 때. 단계를 자동으로 올려 가며 맞춰요.")
        hint.setObjectName("hint")
        h.addWidget(hint)
        h.addStretch(1)
        cl2.addLayout(h)
        note = QLabel("💡 한글·워드에서 바로 저장한 글자 위주 PDF는 이미 가벼워서 거의 줄지 않아요. 스캔본·사진이 많은 PDF에서 효과가 커요.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        cl2.addWidget(note)
        lay.addWidget(c2)

        self.result = QLabel("")
        self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.result)
        row = QHBoxLayout()
        row.addStretch(1)
        self.go = primary("압축하기")
        row.addWidget(self.go)
        lay.addLayout(row)

        self.target_on.toggled.connect(self._target_toggled)
        self.target.valueChanged.connect(lambda: self.target_on.setChecked(True))
        self.fl.changed.connect(lambda: self.go.setEnabled(self.fl.count() > 0 and self.fl.ready()))
        self.go.clicked.connect(self.run)
        self.go.setEnabled(False)
        self.level = "보통"
        self.set_level("보통")

    def set_level(self, name: str):
        self.level = name
        self.target_on.setChecked(False)
        for k, cd in self.cards.items():
            cd.set_on(k == name)

    def _target_toggled(self, on: bool):
        for k, cd in self.cards.items():
            cd.set_on(not on and k == self.level)

    def run(self):
        paths = self.fl.paths()
        target = int(self.target.value() * 1024 * 1024) if self.target_on.isChecked() else None
        level = self.level
        pw = dict(self.win.passwords)

        def job(progress=None):
            results = []
            for k, p in enumerate(paths, 1):
                out = default_out(p, "압축")
                def prog(c, t, m, k=k):
                    if progress:
                        progress(c, t, f"[{k}/{len(paths)}] {os.path.basename(p)} — {m}")
                if target:
                    r = E.compress_to_target(p, out, target, pw.get(p), prog)
                else:
                    r = E.compress(p, out, level, pw.get(p), prog)
                results.append((p, r))
            return results

        self.win.start(job, on_done=self.show_result)

    def show_result(self, results):
        lines = []
        warn = False
        for p, r in results:
            name = os.path.basename(p)
            line = f"• {name}:  {E.human_size(r.before)} → <b>{E.human_size(r.after)}</b>"
            if r.after < r.before:
                line += f"  ({r.percent:.0f}% 줄어듦)"
            else:
                line += "  (더 줄일 사진이 없어 원본과 같아요)"
            if not r.reached_target:
                line += "  ⚠ 가장 강하게 줄여도 목표 용량보다 커요"
                warn = True
            lines.append(line)
        self.result.setText("<br>".join(lines))
        self.result.setObjectName("resultWarn" if warn else "resultOk")
        self.result.style().unpolish(self.result)
        self.result.style().polish(self.result)
        self.win.finished(f"압축 완료! 파일 {len(results)}개", results[0][1].out_path)


# ====================================================================== 5. 사진 → PDF
class ImagesPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("사진 → PDF", "폰으로 찍은 사진이나 스캔 이미지를 PDF 하나로 묶어요. 목록 순서대로 쪽이 만들어져요. 폴더를 통째로 끌어다 놓아도 돼요.")
        self.setLayout(lay)
        self.fl = FileList(IMG_EXT, win, show_pages=False)
        c, cl = card()
        cl.addWidget(file_list_panel(self.fl, "사진 추가", "사진 (*.jpg *.jpeg *.png *.bmp *.gif *.tif *.tiff *.webp)", win))
        lay.addWidget(c, 1)
        c2, cl2 = card("쪽 크기")
        h = QHBoxLayout()
        self.mode = QComboBox()
        self.mode.addItems(["A4 용지에 맞추기 (인쇄용, 추천)", "사진 크기 그대로"])
        h.addWidget(self.mode)
        h.addSpacing(20)
        self.margin_label = QLabel("여백")
        h.addWidget(self.margin_label)
        self.margin = QSpinBox()
        self.margin.setRange(0, 50)
        self.margin.setValue(10)
        self.margin.setSuffix(" mm")
        h.addWidget(self.margin)
        h.addStretch(1)
        cl2.addLayout(h)
        tip = QLabel("가로로 긴 사진은 자동으로 가로 A4 쪽이 돼요. 폰 사진의 회전 정보도 자동으로 반영해요.")
        tip.setObjectName("hint")
        cl2.addWidget(tip)
        lay.addWidget(c2)
        row = QHBoxLayout()
        row.addStretch(1)
        self.go = primary("PDF 만들기")
        row.addWidget(self.go)
        lay.addLayout(row)
        self.mode.currentIndexChanged.connect(lambda i: (self.margin.setEnabled(i == 0), self.margin_label.setEnabled(i == 0)))
        self.fl.changed.connect(lambda: self.go.setEnabled(self.fl.count() > 0))
        self.go.setEnabled(False)
        self.go.clicked.connect(self.run)

    def run(self):
        paths = self.fl.paths()
        out, _ = QFileDialog.getSaveFileName(self, "저장할 곳", default_out(paths[0], "사진모음"), "PDF (*.pdf)")
        if not out:
            return
        mode = "A4" if self.mode.currentIndex() == 0 else "original"
        self.win.start(E.images_to_pdf, paths, out, mode, self.margin.value(),
                       on_done=lambda r: self.win.finished(f"PDF 만들기 완료! 사진 {len(paths)}장 → {len(paths)}쪽", r))


# ====================================================================== 6. PDF → 사진
class ToImagesPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("PDF → 사진", "PDF의 각 쪽을 그림 파일로 저장해요. PPT나 문서에 그림으로 넣을 때 편해요. 원본 옆에 새 폴더로 저장돼요.")
        self.setLayout(lay)
        self.drop = DropZone(win)
        lay.addWidget(self.drop)
        c, cl = card("설정")
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(10)
        g.addWidget(QLabel("파일 형식"), 0, 0)
        self.fmt = QComboBox()
        self.fmt.addItems(["PNG (선명함, 글자·그림 자료에 추천)", "JPG (용량 작음, 사진 위주 자료)"])
        g.addWidget(self.fmt, 0, 1)
        g.addWidget(QLabel("화질"), 1, 0)
        self.dpi = QComboBox()
        self.dpi.addItems(["보통 (150dpi) — PPT·화면용 추천", "화면용 (96dpi) — 가장 가벼움", "고화질 (300dpi) — 인쇄용"])
        g.addWidget(self.dpi, 1, 1)
        g.addWidget(QLabel("저장할 쪽"), 2, 0)
        rh = QHBoxLayout()
        self.all = QRadioButton("모든 쪽")
        self.some = QRadioButton("일부만:")
        self.all.setChecked(True)
        self.pages = QLineEdit()
        self.pages.setPlaceholderText("예: 1-3, 5")
        rh.addWidget(self.all)
        rh.addWidget(self.some)
        rh.addWidget(self.pages, 1)
        g.addLayout(rh, 2, 1)
        g.setColumnStretch(1, 1)
        cl.addLayout(g)
        lay.addWidget(c)
        lay.addStretch(1)
        row = QHBoxLayout()
        row.addStretch(1)
        self.go = primary("사진으로 저장하기")
        row.addWidget(self.go)
        lay.addLayout(row)
        self.pages.textEdited.connect(lambda: self.some.setChecked(True))
        self.drop.picked.connect(lambda: self.go.setEnabled(True))
        self.go.setEnabled(False)
        self.go.clicked.connect(self.run)

    def run(self):
        p = self.drop.path
        pages = None
        if self.some.isChecked():
            try:
                pages = [i for g in E.parse_ranges(self.pages.text(), self.drop.pages()) for i in g]
            except ValueError as e:
                self.win.toast(str(e), warn=True)
                return
        dpi = [150, 96, 300][self.dpi.currentIndex()]
        fmt = "PNG" if self.fmt.currentIndex() == 0 else "JPG"
        out_dir = E._unique(os.path.splitext(p)[0] + "_사진")
        self.win.start(E.pdf_to_images, p, out_dir, dpi, fmt, pages, password=self.win.passwords.get(p),
                       on_done=lambda r: self.win.finished(f"저장 완료! 그림 {len(r)}장을 '{os.path.basename(out_dir)}' 폴더에 저장했어요.", r[0]))


# ====================================================================== 7. 비밀번호
class PasswordPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        _, lay = base_page("비밀번호 걸기 · 풀기",
                           "개인정보가 담긴 문서를 보낼 때 잠가 두세요. 강력한 AES-256 방식으로 잠가요. 결과는 원본 옆에 새 파일로 저장돼요.")
        self.setLayout(lay)
        self.drop = DropZone(win, text="PDF 파일 하나를 여기로 끌어다 놓으세요")
        lay.addWidget(self.drop)

        self.lock_card, cl = card("🔒  비밀번호 걸기")
        g = QGridLayout()
        g.addWidget(QLabel("비밀번호"), 0, 0)
        self.pw1 = QLineEdit()
        self.pw1.setEchoMode(QLineEdit.Password)
        g.addWidget(self.pw1, 0, 1)
        g.addWidget(QLabel("한 번 더"), 1, 0)
        self.pw2 = QLineEdit()
        self.pw2.setEchoMode(QLineEdit.Password)
        g.addWidget(self.pw2, 1, 1)
        self.show_pw = QCheckBox("비밀번호 보이기")
        g.addWidget(self.show_pw, 0, 2)
        g.setColumnStretch(1, 1)
        cl.addLayout(g)
        h = QHBoxLayout()
        self.allow_print = QCheckBox("인쇄 허용")
        self.allow_copy = QCheckBox("글자 복사 허용")
        self.allow_print.setChecked(True)
        self.allow_copy.setChecked(True)
        h.addWidget(self.allow_print)
        h.addWidget(self.allow_copy)
        h.addStretch(1)
        self.go_lock = primary("비밀번호 걸어 저장")
        h.addWidget(self.go_lock)
        cl.addLayout(h)
        warn = QLabel("⚠ 비밀번호를 잊어버리면 이 프로그램으로도 열 수 없어요. 꼭 따로 적어 두세요.")
        warn.setObjectName("resultWarn")
        cl.addWidget(warn)
        lay.addWidget(self.lock_card)

        self.unlock_card, cl2 = card("🔓  비밀번호 풀기",
                                     "비밀번호를 아는 PDF에서 잠금을 없앤 사본을 만들어요. (파일을 넣을 때 입력한 비밀번호를 사용해요)")
        h2 = QHBoxLayout()
        h2.addStretch(1)
        self.go_unlock = primary("잠금 풀어 저장")
        h2.addWidget(self.go_unlock)
        cl2.addLayout(h2)
        lay.addWidget(self.unlock_card)
        lay.addStretch(1)

        self.show_pw.toggled.connect(lambda on: [w.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password) for w in (self.pw1, self.pw2)])
        self.drop.picked.connect(self.update_state)
        self.go_lock.clicked.connect(self.lock)
        self.go_unlock.clicked.connect(self.unlock)
        self.update_state()

    def update_state(self, *a):
        p = self.drop.path
        enc = bool(p) and self.drop.encrypted
        self.go_lock.setEnabled(bool(p))
        self.go_unlock.setEnabled(enc)
        self.unlock_card.setVisible(enc)
        if p and enc:
            self.lock_card.setVisible(False)
        else:
            self.lock_card.setVisible(True)

    def lock(self):
        p = self.drop.path
        a, b = self.pw1.text(), self.pw2.text()
        if not a:
            self.win.toast("비밀번호를 입력해 주세요.", warn=True)
            return
        if a != b:
            self.win.toast("두 비밀번호가 서로 달라요. 다시 확인해 주세요.", warn=True)
            return
        out = default_out(p, "잠금")
        self.win.start(E.encrypt, p, out, a, self.allow_print.isChecked(), self.allow_copy.isChecked(),
                       password=self.win.passwords.get(p),
                       on_done=lambda r: (self.pw1.clear(), self.pw2.clear(),
                                          self.win.finished("비밀번호를 걸었어요!", r)))

    def unlock(self):
        p = self.drop.path
        out = default_out(p, "잠금해제")
        self.win.start(E.decrypt, p, out, self.win.passwords.get(p, ""),
                       on_done=lambda r: self.win.finished("잠금을 풀었어요!", r))


# progress 인자를 받지 않는 함수를 Worker에서 쓸 수 있게 감싸기
for _name in ("encrypt", "decrypt"):
    _fn = getattr(E, _name)
    setattr(E, _name, (lambda f: (lambda *a, progress=None, **k: f(*a, **k)))(_fn))


# ====================================================================== 8. 정보
class AboutPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        _, lay = base_page(f"{APP_NAME}  {APP_VERSION}", "모든 작업이 내 컴퓨터 안에서만 처리돼요. 파일이 인터넷으로 나가지 않고, 용량·횟수 제한도 없어요.")
        self.setLayout(lay)
        c, cl = card("사용한 무료 부품(오픈소스)과 사용 조건")
        t = QLabel(
            "• pypdf — BSD-3-Clause\n"
            "• pikepdf — MPL-2.0 (내부 qpdf: Apache-2.0)\n"
            "• pypdfium2 / PDFium — Apache-2.0, BSD-3-Clause\n"
            "• Pillow — MIT-CMU\n"
            "• Qt for Python (PySide6) — LGPL-3.0\n\n"
            "모두 무료로 쓰고 배포할 수 있는 조건이에요. 자세한 내용은 함께 들어 있는 '라이선스 안내.txt'를 보세요.")
        t.setObjectName("hint")
        t.setTextInteractionFlags(Qt.TextSelectableByMouse)
        cl.addWidget(t)
        lay.addWidget(c)
        c2, cl2 = card("사용 팁")
        tips = QLabel(
            "• 대부분의 화면에서 파일을 창 위로 끌어다 놓을 수 있어요.\n"
            "• 저장한 결과는 원본을 바꾸지 않고 항상 새 파일로 만들어요.\n"
            "• 암호가 걸린 PDF를 넣으면 비밀번호를 한 번만 물어보고 기억해 둬요(프로그램을 끄면 잊어요).\n"
            "• 아래쪽 '폴더 열기'를 누르면 방금 만든 파일이 있는 폴더가 열려요.")
        tips.setObjectName("hint")
        cl2.addWidget(tips)
        lay.addWidget(c2)
        lay.addStretch(1)


# ====================================================================== 메인 창
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} · 합치기와 줄이기")
        icon_file = samtheme.icon_path("pdf", resource_path("icon.ico"))
        if os.path.exists(icon_file):
            self.setWindowIcon(QIcon(icon_file))
        self.resize(1180, 780)
        self.setMinimumSize(980, 660)
        self.passwords: dict[str, str] = {}
        self.last_dir = os.path.expanduser("~")
        self.last_output: Optional[str] = None
        self._thread: Optional[QThread] = None
        self._bg_jobs: set = set()
        self._eta_total, self._eta_start, self._eta_base, self._eta_last = -1, 0.0, 0, 0

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        outer.addLayout(body, 1)

        # 왼쪽 메뉴
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(230)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 20, 14, 14)
        sl.setSpacing(4)
        brow = QHBoxLayout()
        brow.setSpacing(8)
        logo = QLabel()
        if not self.windowIcon().isNull():
            logo.setPixmap(self.windowIcon().pixmap(32, 32))
        brand = QLabel(APP_NAME)
        brand.setObjectName("brand")
        brow.addWidget(logo)
        brow.addWidget(brand)
        brow.addStretch(1)
        sl.addLayout(brow)
        sl.addSpacing(16)

        self.stack = QStackedWidget()
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        pages = [
            ("정리하기", None),
            ("합치기", MergePage),
            ("페이지 편집", OrganizePage),
            ("나누기", SplitPage),
            ("압축 (용량 줄이기)", CompressPage),
            ("바꾸기", None),
            ("사진 → PDF", ImagesPage),
            ("PDF → 사진", ToImagesPage),
            ("보안", None),
            ("비밀번호 걸기·풀기", PasswordPage),
        ]
        for label, cls in pages:
            if cls is None:
                s = QLabel(label)
                s.setObjectName("navSection")
                sl.addWidget(s)
                continue
            self._add_nav(sl, label, cls(self))
        sl.addStretch(1)
        self._add_nav(sl, "프로그램 정보", AboutPage(self))
        body.addWidget(side)
        body.addWidget(self.stack, 1)
        self.nav_group.buttons()[0].setChecked(True)

        # 아래쪽 상태 표시줄
        bar = QFrame()
        bar.setObjectName("statusBar")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(18, 10, 18, 10)
        self.status = QLabel("준비됐어요. 왼쪽에서 하고 싶은 작업을 골라 주세요.")
        self.status.setObjectName("hint")
        self.prog = QProgressBar()
        self.prog.setFixedWidth(260)
        self.prog.setVisible(False)
        self.open_btn = btn("📂 폴더 열기")
        self.open_btn.setVisible(False)
        self.open_btn.clicked.connect(self.open_folder)
        bl.addWidget(self.status, 1)
        bl.addWidget(self.prog)
        bl.addWidget(self.open_btn)
        outer.addWidget(bar)

    def _add_nav(self, layout, label, page):
        b = QPushButton(label)
        b.setObjectName("navBtn")
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        idx = self.stack.addWidget(page)
        b.clicked.connect(lambda: self.stack.setCurrentIndex(idx))
        self.nav_group.addButton(b)
        layout.addWidget(b)

    def closeEvent(self, e):
        if self._thread is not None:
            ans = QMessageBox.question(self, APP_NAME,
                                       "아직 작업 중이에요. 지금 끄면 만들던 파일은 완성되지 않아요.\n그래도 끌까요?")
            if ans != QMessageBox.Yes:
                e.ignore()
                return
            os._exit(0)  # 진행 중인 작업까지 바로 멈추고 종료
        for job in list(self._bg_jobs):
            job.thread.quit()
            job.thread.wait(5000)
        e.accept()

    # ---------- 비밀번호
    def ensure_password(self, path: str, needs: Optional[bool] = None) -> bool:
        """암호 걸린 PDF면 비밀번호를 물어 기억. 열 수 있으면 True."""
        if path in self.passwords:
            return True
        if needs is None:
            try:
                needs = E.needs_password(path)
            except Exception:
                return True  # 열 수 없는 파일은 이후 단계에서 안내
        if not needs:
            return True
        msg = f"'{os.path.basename(path)}' 에 비밀번호가 걸려 있어요.\n비밀번호를 입력해 주세요."
        while True:
            pw, ok = QInputDialog.getText(self, "비밀번호 필요", msg, QLineEdit.Password)
            if not ok:
                return False
            if E.check_password(path, pw):
                self.passwords[path] = pw
                return True
            msg = "비밀번호가 맞지 않아요. 다시 입력해 주세요."

    # ---------- 작업 실행
    def start(self, fn, *args, on_done=None, quiet=False, **kwargs):
        if self._thread is not None:
            self.toast("다른 작업이 아직 진행 중이에요. 잠시만 기다려 주세요.", warn=True)
            return
        self.open_btn.setVisible(False)
        self.prog.setVisible(True)
        self.prog.setRange(0, 0)
        self._eta_total = -1
        self.status.setStyleSheet("")
        self.status.setText("작업 중…")
        QApplication.setOverrideCursor(Qt.BusyCursor)
        th = QThread(self)
        wk = Worker(fn, *args, **kwargs)
        wk.moveToThread(th)
        th.started.connect(wk.run)
        # 결과는 반드시 화면(메인) 쪽에서 받도록 MainWindow의 메서드에 연결
        wk.progress.connect(self._on_progress, Qt.QueuedConnection)
        wk.done.connect(self._on_done, Qt.QueuedConnection)
        wk.failed.connect(self._on_failed, Qt.QueuedConnection)
        self._thread, self._worker, self._pending_done = th, wk, on_done
        th.start()

    def _on_done(self, result):
        self._end(self._thread, self._worker, ok=True, result=result, on_done=self._pending_done)

    def _on_failed(self, msg):
        self._end(self._thread, self._worker, ok=False, msg=msg)

    def _on_progress(self, cur, total, msg):
        now = time.monotonic()
        if total > 0:
            self.prog.setRange(0, total)
            self.prog.setValue(cur)
            # 남은 시간 계산: 같은 단계(전체 개수 같음) 안에서 지금까지의 속도로 어림
            if total != self._eta_total or cur < self._eta_last:
                self._eta_total, self._eta_start, self._eta_base = total, now, cur
            self._eta_last = cur
            done = cur - self._eta_base
            elapsed = now - self._eta_start
            if done >= 3 and elapsed >= 3 and cur < total:
                msg += "   ·   " + _fmt_remaining(elapsed / done * (total - cur))
            elif cur < total and cur > 0:
                msg += "   ·   남은 시간 계산 중…"
        else:
            self.prog.setRange(0, 0)  # 얼마나 걸릴지 모를 때는 왔다 갔다 하는 막대
            self._eta_total = -1
        if msg:
            self.status.setText(msg)

    def run_bg(self, fn, *args, on_done=None, **kwargs):
        """화면을 멈추지 않고 뒤에서 가벼운 일을 처리 (파일 확인 등). 다른 작업과 동시에 가능."""
        job = _BgJob(self, fn, args, kwargs, on_done)
        self._bg_jobs.add(job)
        job.start()

    def _end(self, th, wk, ok, result=None, msg="", on_done=None):
        QApplication.restoreOverrideCursor()
        th.quit()
        th.wait()
        wk.deleteLater()
        th.deleteLater()
        self._thread = None
        self.prog.setVisible(False)
        if ok:
            self.status.setText("완료")
            if on_done:
                on_done(result)
        else:
            self.status.setText("문제가 생겼어요.")
            QMessageBox.warning(self, APP_NAME, msg)

    def finished(self, text: str, out_path: Optional[str]):
        self.last_output = out_path
        if out_path:
            self.last_dir = os.path.dirname(out_path)
        self.status.setText("✅ " + text)
        self.status.setStyleSheet("color: #1E7A45; font-weight: 700;")
        self.open_btn.setVisible(bool(out_path))

    def toast(self, text: str, warn: bool = False):
        self.status.setText(("⚠ " if warn else "") + text)
        self.status.setStyleSheet("color: #9A5A08;" if warn else "")
        self.open_btn.setVisible(False)

    def open_folder(self):
        if not self.last_output:
            return
        target = self.last_output
        if sys.platform.startswith("win") and os.path.isfile(target):
            import subprocess
            subprocess.Popen(["explorer", "/select,", os.path.normpath(target)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(target) if os.path.isfile(target) else target))


def main():
    multiprocessing.freeze_support()  # exe에서 여러 코어(일꾼 프로세스)를 쓰기 위해 꼭 필요
    if sys.platform.startswith("win"):
        try:  # 작업 표시줄에 파이썬 아이콘 대신 프로그램 아이콘이 보이게
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("moonjongcheol.pdfdogu")
        except Exception:
            pass
    smooth.before_app()          # 윈도우에서 글자를 또렷하게 (QApplication 전에)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    family, has_bold = samtheme.load_font()   # 한결에서 고른 글꼴 (없으면 맑은 고딕)
    f = QFont(family or ("Malgun Gothic" if sys.platform.startswith("win") else "Noto Sans CJK KR"))
    f.setPixelSize(14)
    app.setFont(f)
    style = STYLE.replace("CHECK_PNG", resource_path("check.png").replace("\\", "/"))
    if family and not has_bold:   # 굵은 글꼴이 따로 없는 글꼴은 억지로 굵게 하면 뭉개져 보인다
        style = re.sub(r"font-weight:\s*\d+;", "", style)
    app.setStyleSheet(style)
    smooth.smooth_text(app)      # 글자를 부드럽게 (창을 만들기 전에)
    w = MainWindow()
    w.show()
    smooth.install(app, w)       # 부드러운 스크롤·화면 전환
    try:  # 켜는 중 화면 닫기 (exe로 실행할 때만 있음)
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass
    # 프로그램 아이콘 위로 PDF를 끌어다 놓아 실행하면 페이지 편집에서 열기
    files = [a for a in sys.argv[1:] if os.path.isfile(a)]
    if files:
        w.nav_group.buttons()[1].click()
        w.stack.widget(1).load(files, replace=True)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
