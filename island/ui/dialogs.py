"""Consistent Apple-inspired sheets for native Island dialogs."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core import theme


def dialog_style(is_dark: bool) -> str:
    surface, field, line, ink, muted, primary, primary_ink, danger = (
        ("#171719", "#232326", "#37373D", "#F5F5F7", "#BFBFC8", "#73AFFB", "#071B36", "#FF817B")
        if is_dark else
        ("#FFFFFF", "#F1F2F6", "#D0D2DC", "#1C1C1E", "#535864", "#005EC4", "#FFFFFF", "#A82C2A")
    )
    return f"""
    QDialog {{ color: {ink}; font-family: 'Segoe UI'; font-size: 13px; }}
    QFileDialog {{ background: {surface}; }}
    QFrame#sheet {{ background: {surface}; border: 1px solid {line}; border-radius: 20px; }}
    QLabel {{ color: {ink}; background: transparent; }}
    QLabel#sheetTitle {{ font-size: 23px; font-weight: 600; }}
    QLabel#sheetHint, QLabel#fieldLabel {{ color: {muted}; }}
    QLabel#fieldLabel {{ font-weight: 600; }}
    QLabel#sheetError {{ color: {danger}; }}
    QFrame#sheetDivider {{ background: {line}; }}
    QLineEdit, QPlainTextEdit, QComboBox, QAbstractSpinBox {{
        background: {field}; color: {ink}; selection-background-color: {primary};
        selection-color: {primary_ink}; border: 1px solid {line}; border-radius: 9px;
        padding: 6px 10px; min-height: 22px;
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QAbstractSpinBox:focus {{
        border-color: {primary};
    }}
    QComboBox::drop-down {{ border: none; width: 27px; background: transparent; }}
    QComboBox QAbstractItemView, QCalendarWidget QAbstractItemView, QMenu, QTreeView, QListView {{
        background: {surface}; color: {ink}; selection-background-color: {primary}; selection-color: {primary_ink};
    }}
    QCalendarWidget QWidget#qt_calendar_navigationbar {{ background: {field}; }}
    QCalendarWidget QToolButton, QCalendarWidget QSpinBox {{ color: {ink}; }}
    QMenu::item {{ padding: 5px 12px; }}
    QMenu::item:selected {{ background: {primary}; color: {primary_ink}; }}
    QPushButton {{
        min-height: 32px; padding: 0 15px; color: {ink}; background: {field};
        border: 1px solid {line}; border-radius: 9px; font-weight: 600;
    }}
    QPushButton:hover, QPushButton:focus {{ border-color: {primary}; }}
    QPushButton#sheetPrimary {{ background: {primary}; color: {primary_ink}; border-color: {primary}; }}
    QPushButton#sheetPrimary:focus {{ border: 2px solid {ink}; }}
    QPushButton#sheetPrimary:disabled {{ color: {muted}; background: {field}; border-color: {line}; }}
    QPushButton#sheetPaste {{ color: {primary}; min-height: 30px; }}
    QPushButton#sheetDanger {{ color: {danger}; }}
    """


def uses_dark(parent: QWidget) -> bool:
    return getattr(getattr(parent, "colors", theme.get_palette("dark")), "is_dark", True)


class IslandSheet(QDialog):
    def __init__(self, parent: QWidget, title: str, hint: str = "", width: int = 408):
        super().__init__(parent, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(title)
        self.setAccessibleName(title)
        self.setStyleSheet(dialog_style(uses_dark(parent)))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)
        self.panel = QFrame(self)
        self.panel.setObjectName("sheet")
        outer.addWidget(self.panel)
        self.content = QVBoxLayout(self.panel)
        self.content.setContentsMargins(22, 19, 22, 19)
        self.content.setSpacing(11)
        screen = parent.screen()
        room = screen.availableGeometry().width() - 30 if screen else width
        self.setFixedWidth(min(width, max(280, room)))
        heading = QLabel(title, self.panel)
        heading.setObjectName("sheetTitle")
        heading.setWordWrap(True)
        self.content.addWidget(heading)
        if hint:
            subtitle = QLabel(hint, self.panel)
            subtitle.setObjectName("sheetHint")
            subtitle.setWordWrap(True)
            self.content.addWidget(subtitle)

    def center(self) -> None:
        self.adjustSize()
        anchor = self.parentWidget()
        screen = anchor.screen() if anchor is not None else self.screen()
        if screen:
            self.move(screen.availableGeometry().center() - self.rect().center())

    def add_buttons(self, label: str, *, ok: bool = False) -> QDialogButtonBox:
        footer = QFrame(self.panel)
        footer.setObjectName("sheetDivider")
        footer.setFixedHeight(1)
        self.content.addWidget(footer)
        action = QDialogButtonBox.StandardButton.Ok if ok else QDialogButtonBox.StandardButton.Save
        buttons = QDialogButtonBox(action | QDialogButtonBox.StandardButton.Cancel, parent=self.panel)
        primary = buttons.button(action)
        primary.setObjectName("sheetPrimary")
        primary.setText(label)
        primary.setDefault(True)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setAutoDefault(False)
        self.content.addWidget(buttons)
        return buttons

    def add_field(self, label: str, field: QWidget, *, paste: bool = False) -> None:
        caption = QLabel(label, self.panel)
        caption.setObjectName("fieldLabel")
        caption.setBuddy(field)
        field.setAccessibleName(label)
        self.content.addWidget(caption)
        if paste and isinstance(field, (QLineEdit, QPlainTextEdit)):
            row = QHBoxLayout()
            row.setSpacing(8)
            row.addWidget(field, 1)
            button = QPushButton("Paste", self.panel)
            button.setAccessibleName(f"Paste into {label}")
            button.setObjectName("sheetPaste")
            button.setAutoDefault(False)
            button.clicked.connect(field.paste)
            if isinstance(field, QPlainTextEdit):
                row.addWidget(button, alignment=Qt.AlignmentFlag.AlignTop)
            else:
                row.addWidget(button)
            self.content.addLayout(row)
        else:
            self.content.addWidget(field)

    def feedback(self) -> QLabel:
        label = QLabel(self.panel)
        label.setObjectName("sheetError")
        label.setWordWrap(True)
        label.hide()
        self.content.addWidget(label)
        return label

