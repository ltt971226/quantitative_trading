"""可复用 UI 小组件。"""

from __future__ import annotations

from typing import Iterable

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class MetricCard(QFrame):
    def __init__(self, title: str, value: str = "-", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("metricCard")
        self.setStyleSheet(
            "#metricCard { background:#161b22; border:1px solid #30363d; border-radius:8px; }"
        )
        lay = QVBoxLayout(self)
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("subtitle")
        self.value_lbl = QLabel(value)
        self.value_lbl.setObjectName("metric")
        lay.addWidget(self.title_lbl)
        lay.addWidget(self.value_lbl)

    def set_value(self, value: str, negative: bool = False) -> None:
        self.value_lbl.setText(value)
        self.value_lbl.setObjectName("metricNeg" if negative else "metric")
        self.value_lbl.style().unpolish(self.value_lbl)
        self.value_lbl.style().polish(self.value_lbl)


class MetricRow(QWidget):
    def __init__(self, titles: Iterable[str], parent=None) -> None:
        super().__init__(parent)
        self.cards: list[MetricCard] = []
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        for t in titles:
            card = MetricCard(t)
            self.cards.append(card)
            lay.addWidget(card)

    def set_values(self, values: list[tuple[str, bool]]) -> None:
        for card, (val, neg) in zip(self.cards, values):
            card.set_value(val, neg)


def fill_table(table: QTableWidget, headers: list[str], rows: list[list[str]]) -> None:
    table.clear()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    table.setAlternatingRowColors(True)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            item = QTableWidgetItem(val)
            item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
            table.setItem(r, c, item)
    table.resizeColumnsToContents()
