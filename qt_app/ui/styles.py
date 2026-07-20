"""深色专业交易终端风格。"""

APP_STYLE = """
QWidget {
    background-color: #0f1419;
    color: #e7ecf3;
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #0f1419;
}
QTabWidget::pane {
    border: 1px solid #243041;
    background: #121821;
    border-radius: 6px;
    top: -1px;
}
QTabBar::tab {
    background: #1a2330;
    color: #9aa7b8;
    padding: 10px 18px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    border: 1px solid #243041;
}
QTabBar::tab:selected {
    background: #1e3a5f;
    color: #f0f6ff;
    font-weight: 600;
}
QPushButton {
    background-color: #1f6feb;
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: 600;
}
QPushButton:hover { background-color: #388bfd; }
QPushButton:pressed { background-color: #1558b0; }
QPushButton:disabled { background-color: #30363d; color: #8b949e; }
QPushButton#secondary {
    background-color: #21262d;
    border: 1px solid #30363d;
}
QPushButton#danger { background-color: #da3633; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {
    background-color: #0d1117;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 6px 10px;
    selection-background-color: #1f6feb;
}
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: #161b22;
    border: 1px solid #30363d;
    selection-background-color: #1f6feb;
}
QTableWidget, QTableView, QTreeWidget {
    background-color: #0d1117;
    alternate-background-color: #121821;
    gridline-color: #243041;
    border: 1px solid #243041;
    border-radius: 4px;
}
QHeaderView::section {
    background-color: #161b22;
    color: #9aa7b8;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #30363d;
    font-weight: 600;
}
QTextEdit, QPlainTextEdit {
    background-color: #0d1117;
    border: 1px solid #243041;
    border-radius: 4px;
    padding: 8px;
    font-family: Consolas, "Cascadia Mono", monospace;
}
QGroupBox {
    border: 1px solid #243041;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #79c0ff;
}
QLabel#title {
    font-size: 22px;
    font-weight: 700;
    color: #f0f6ff;
}
QLabel#subtitle { color: #8b949e; }
QLabel#metric {
    font-size: 20px;
    font-weight: 700;
    color: #3fb950;
}
QLabel#metricNeg { font-size: 20px; font-weight: 700; color: #f85149; }
QStatusBar {
    background: #010409;
    color: #8b949e;
    border-top: 1px solid #243041;
}
QSplitter::handle { background: #243041; }
QProgressBar {
    border: 1px solid #30363d;
    border-radius: 4px;
    text-align: center;
    background: #0d1117;
}
QProgressBar::chunk { background: #1f6feb; border-radius: 3px; }
"""
