"""QuantDesk 启动入口。"""

from __future__ import annotations

import sys
from pathlib import Path

# 保证以脚本方式启动时可找到包
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> int:
    from PyQt6.QtWidgets import QApplication

    from qt_app.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("QuantDesk")
    app.setOrganizationName("quantitative_trading")
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
