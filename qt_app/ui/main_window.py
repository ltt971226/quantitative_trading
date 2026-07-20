"""主窗口：行情态势 / 策略 / 回测 / 挖掘 / 交易。"""

from __future__ import annotations

from typing import Optional

import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QTableWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from qt_app.core.engine import TradingEngine
from qt_app.strategies.registry import get_registry

from .styles import APP_STYLE
from .widgets import MetricRow, fill_table
from .workers import run_in_thread


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.engine = TradingEngine()
        self._threads: list = []
        self.setWindowTitle("QuantDesk · 量化交易工作台")
        self.resize(1400, 900)
        self.setStyleSheet(APP_STYLE)
        pg.setConfigOptions(antialias=True, foreground="#e7ecf3", background="#0d1117")

        self._build_menu()
        self._build_body()
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("就绪 · 凭证请配置于 .env，切勿写入代码")

        ok, msg = self.engine.connect_broker(prefer_qmt=True)
        self.statusBar().showMessage(msg)
        self._refresh_account()

    def _build_menu(self) -> None:
        bar = self.menuBar()
        file_menu = bar.addMenu("文件")
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        help_menu = bar.addMenu("帮助")
        act_about = QAction("关于 / QMT 配置", self)
        act_about.triggered.connect(self._show_about)
        help_menu.addAction(act_about)

    def _build_body(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        t = QLabel("QuantDesk")
        t.setObjectName("title")
        s = QLabel("策略自适应 · 数据挖掘 · 回测 · 国金 QMT")
        s.setObjectName("subtitle")
        title_box.addWidget(t)
        title_box.addWidget(s)
        header.addLayout(title_box)
        header.addStretch()

        header.addWidget(QLabel("标的"))
        self.symbol_edit = QLineEdit("600519")
        self.symbol_edit.setFixedWidth(120)
        header.addWidget(self.symbol_edit)

        self.btn_load = QPushButton("加载行情")
        self.btn_load.clicked.connect(self.on_load)
        header.addWidget(self.btn_load)

        self.btn_auto = QPushButton("自动选策略")
        self.btn_auto.clicked.connect(self.on_auto_select)
        header.addWidget(self.btn_auto)
        layout.addLayout(header)

        self.metrics = MetricRow(
            ["市场态势", "推荐策略", "总收益", "夏普", "最大回撤", "账户权益"]
        )
        layout.addWidget(self.metrics)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._build_overview_tab()
        self._build_strategy_tab()
        self._build_backtest_tab()
        self._build_mining_tab()
        self._build_trade_tab()

    def _build_overview_tab(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        split = QSplitter(Qt.Orientation.Horizontal)

        left = QWidget()
        ll = QVBoxLayout(left)
        self.price_plot = pg.PlotWidget(title="价格 / 均线")
        self.price_plot.showGrid(x=True, y=True, alpha=0.2)
        ll.addWidget(self.price_plot)
        self.regime_text = QTextEdit()
        self.regime_text.setReadOnly(True)
        self.regime_text.setMaximumHeight(140)
        ll.addWidget(self.regime_text)
        split.addWidget(left)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.addWidget(QLabel("策略库"))
        self.strategy_table = QTableWidget()
        rl.addWidget(self.strategy_table)
        split.addWidget(right)
        split.setSizes([900, 500])
        lay.addWidget(split)
        self.tabs.addTab(w, "总览")
        self._reload_strategy_table()

    def _build_strategy_tab(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        row.addWidget(QLabel("手动选择策略"))
        self.strategy_combo = QComboBox()
        for meta in get_registry().list_metas():
            self.strategy_combo.addItem(f"{meta.name} ({meta.id})", meta.id)
        row.addWidget(self.strategy_combo, 1)
        self.btn_run_selected = QPushButton("用该策略回测")
        self.btn_run_selected.clicked.connect(self.on_backtest_selected)
        row.addWidget(self.btn_run_selected)
        lay.addLayout(row)

        self.strategy_detail = QTextEdit()
        self.strategy_detail.setReadOnly(True)
        lay.addWidget(self.strategy_detail)
        self.strategy_combo.currentIndexChanged.connect(self._update_strategy_detail)
        self._update_strategy_detail()
        self.tabs.addTab(w, "策略中心")

    def _build_backtest_tab(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        row = QHBoxLayout()
        self.btn_bt = QPushButton("运行回测（自动策略）")
        self.btn_bt.clicked.connect(self.on_backtest_auto)
        row.addWidget(self.btn_bt)
        self.btn_compare = QPushButton("全策略对比")
        self.btn_compare.setObjectName("secondary")
        self.btn_compare.clicked.connect(self.on_compare)
        row.addWidget(self.btn_compare)
        row.addStretch()
        lay.addLayout(row)

        self.equity_plot = pg.PlotWidget(title="权益曲线")
        self.equity_plot.showGrid(x=True, y=True, alpha=0.2)
        lay.addWidget(self.equity_plot, 2)

        self.bt_table = QTableWidget()
        lay.addWidget(self.bt_table, 1)
        self.tabs.addTab(w, "回测")

    def _build_mining_tab(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.btn_mine = QPushButton("运行数据挖掘")
        self.btn_mine.clicked.connect(self.on_mine)
        lay.addWidget(self.btn_mine, alignment=Qt.AlignmentFlag.AlignLeft)
        self.mine_summary = QTextEdit()
        self.mine_summary.setReadOnly(True)
        lay.addWidget(self.mine_summary)
        self.factor_table = QTableWidget()
        lay.addWidget(self.factor_table)
        self.tabs.addTab(w, "数据挖掘")

    def _build_trade_tab(self) -> None:
        w = QWidget()
        lay = QVBoxLayout(w)
        tip = QLabel(
            "实盘下单前请确认已登录国金 miniQMT，并在 .env 配置账户与 userdata 路径。"
            "默认优先 QMT，失败自动回退模拟盘。"
        )
        tip.setWordWrap(True)
        tip.setObjectName("subtitle")
        lay.addWidget(tip)

        row = QHBoxLayout()
        self.btn_reconnect = QPushButton("重新连接交易通道")
        self.btn_reconnect.clicked.connect(self.on_reconnect)
        row.addWidget(self.btn_reconnect)
        self.btn_refresh_acc = QPushButton("刷新账户")
        self.btn_refresh_acc.setObjectName("secondary")
        self.btn_refresh_acc.clicked.connect(self._refresh_account)
        row.addWidget(self.btn_refresh_acc)
        row.addStretch()
        lay.addLayout(row)

        self.account_text = QTextEdit()
        self.account_text.setReadOnly(True)
        lay.addWidget(self.account_text)
        self.pos_table = QTableWidget()
        lay.addWidget(self.pos_table)
        self.tabs.addTab(w, "交易 / QMT")

    def symbol(self) -> str:
        return self.symbol_edit.text().strip()

    def _set_busy(self, busy: bool) -> None:
        for b in (
            self.btn_load,
            self.btn_auto,
            self.btn_bt,
            self.btn_compare,
            self.btn_mine,
            self.btn_run_selected,
        ):
            b.setEnabled(not busy)

    def on_load(self) -> None:
        symbol = self.symbol()
        self._set_busy(True)
        self.statusBar().showMessage(f"正在加载 {symbol} ...")

        def job():
            return self.engine.load_bars(symbol)

        def ok(df):
            self._set_busy(False)
            if df is None or df.empty:
                QMessageBox.warning(self, "提示", "未获取到行情，请检查代码或网络")
                return
            self._plot_price(df)
            self.statusBar().showMessage(f"已加载 {symbol}，共 {len(df)} 根K线")
            self.on_auto_select()

        def err(msg):
            self._set_busy(False)
            QMessageBox.critical(self, "加载失败", msg)

        self._threads.append(run_in_thread(self, job, ok, err))

    def on_auto_select(self) -> None:
        symbol = self.symbol()
        self._set_busy(True)

        def job():
            return self.engine.auto_select(symbol)

        def ok(sel):
            self._set_busy(False)
            self.regime_text.setPlainText(sel.reason + "\n\n推荐列表: " + ", ".join(sel.recommended_ids))
            self.metrics.cards[0].set_value(sel.regime.regime.label_zh)
            self.metrics.cards[1].set_value(sel.primary_id)
            # 同步下拉框
            idx = self.strategy_combo.findData(sel.primary_id)
            if idx >= 0:
                self.strategy_combo.setCurrentIndex(idx)
            self.statusBar().showMessage(f"自动策略: {sel.primary_id}")

        def err(msg):
            self._set_busy(False)
            QMessageBox.critical(self, "选策略失败", msg)

        self._threads.append(run_in_thread(self, job, ok, err))

    def on_backtest_auto(self) -> None:
        self._run_backtest(None)

    def on_backtest_selected(self) -> None:
        sid = self.strategy_combo.currentData()
        self._run_backtest(sid)

    def _run_backtest(self, strategy_id: Optional[str]) -> None:
        symbol = self.symbol()
        self._set_busy(True)
        self.statusBar().showMessage("回测运行中...")

        def job():
            return self.engine.run_backtest(symbol, strategy_id)

        def ok(result):
            self._set_busy(False)
            m = result.metrics
            self.metrics.cards[2].set_value(f"{m.get('total_return', 0):.2%}", m.get("total_return", 0) < 0)
            self.metrics.cards[3].set_value(f"{m.get('sharpe', 0):.2f}", m.get("sharpe", 0) < 0)
            self.metrics.cards[4].set_value(f"{m.get('max_drawdown', 0):.2%}", True)
            self.equity_plot.clear()
            y = result.equity.values.astype(float)
            self.equity_plot.plot(y, pen=pg.mkPen("#3fb950", width=2))
            rows = [[
                str(result.meta.get("strategy_id")),
                f"{m.get('total_return', 0):.2%}",
                f"{m.get('ann_return', 0):.2%}",
                f"{m.get('sharpe', 0):.2f}",
                f"{m.get('max_drawdown', 0):.2%}",
                f"{m.get('n_trades', 0):.0f}",
                f"{m.get('final_equity', 0):,.0f}",
            ]]
            fill_table(
                self.bt_table,
                ["策略", "总收益", "年化", "夏普", "最大回撤", "成交次数", "期末权益"],
                rows,
            )
            self.tabs.setCurrentIndex(2)
            self.statusBar().showMessage("回测完成")

        def err(msg):
            self._set_busy(False)
            QMessageBox.critical(self, "回测失败", msg)

        self._threads.append(run_in_thread(self, job, ok, err))

    def on_compare(self) -> None:
        symbol = self.symbol()
        self._set_busy(True)

        def job():
            return self.engine.compare_strategies(symbol)

        def ok(df):
            self._set_busy(False)
            if df is None or df.empty:
                QMessageBox.warning(self, "提示", "无对比结果")
                return
            rows = []
            for _, r in df.iterrows():
                rows.append([
                    str(r.get("name", "")),
                    str(r.get("strategy_id", "")),
                    f"{r.get('total_return', 0):.2%}",
                    f"{r.get('sharpe', 0):.2f}",
                    f"{r.get('max_drawdown', 0):.2%}",
                    f"{r.get('n_trades', 0):.0f}",
                ])
            fill_table(
                self.bt_table,
                ["名称", "ID", "总收益", "夏普", "最大回撤", "成交"],
                rows,
            )
            self.tabs.setCurrentIndex(2)
            self.statusBar().showMessage("策略对比完成（按夏普排序）")

        def err(msg):
            self._set_busy(False)
            QMessageBox.critical(self, "对比失败", msg)

        self._threads.append(run_in_thread(self, job, ok, err))

    def on_mine(self) -> None:
        symbol = self.symbol()
        self._set_busy(True)

        def job():
            return self.engine.mine(symbol)

        def ok(report):
            self._set_busy(False)
            s = report.summary
            lines = [
                f"样本: {s.get('bars')} 根 | {s.get('start')} → {s.get('end')}",
                f"区间收益: {s.get('total_return', 0):.2%}",
                f"年化波动: {s.get('ann_vol', 0):.2%}",
                f"偏度/峰度: {s.get('skew', 0):.3f} / {s.get('kurtosis', 0):.3f}",
                f"最大回撤: {s.get('max_drawdown', 0):.2%}",
                "",
                "洞察:",
                *[f"- {n}" for n in report.notes],
            ]
            self.mine_summary.setPlainText("\n".join(lines))
            rows = []
            for _, r in report.factor_stats.iterrows():
                rows.append([
                    str(r["factor"]),
                    f"{r['mean']:.4f}",
                    f"{r['std']:.4f}",
                    f"{r['ic_next_ret']:.4f}",
                ])
            fill_table(self.factor_table, ["因子", "均值", "标准差", "次日IC"], rows)
            self.tabs.setCurrentIndex(3)
            self.statusBar().showMessage("数据挖掘完成")

        def err(msg):
            self._set_busy(False)
            QMessageBox.critical(self, "挖掘失败", msg)

        self._threads.append(run_in_thread(self, job, ok, err))

    def on_reconnect(self) -> None:
        ok, msg = self.engine.connect_broker(prefer_qmt=True)
        short = msg.split("\n", 1)[0]
        self.statusBar().showMessage(short)
        self.account_text.setPlainText(msg + "\n\n" + self.engine.qmt_checklist())
        self._refresh_account()
        if not ok or self.engine.broker.name != "qmt":
            QMessageBox.information(self, "交易通道说明", msg)

    def _refresh_account(self) -> None:
        try:
            acc = self.engine.account_snapshot()
            lines = [f"{k}: {v}" for k, v in acc.items()]
            self.account_text.setPlainText("\n".join(lines))
            total = acc.get("total_asset")
            if total is not None:
                self.metrics.cards[5].set_value(f"{float(total):,.0f}")
            positions = self.engine.broker.get_positions()
            rows = [
                [
                    str(p.get("symbol", "")),
                    str(p.get("volume", "")),
                    f"{float(p.get('cost_price', 0)):.3f}",
                    f"{float(p.get('last_price', 0)):.3f}",
                ]
                for p in positions
            ]
            fill_table(self.pos_table, ["代码", "数量", "成本", "现价"], rows)
        except Exception as exc:  # noqa: BLE001
            self.account_text.setPlainText(str(exc))

    def _plot_price(self, df) -> None:
        self.price_plot.clear()
        close = df["close"].astype(float).values
        self.price_plot.plot(close, pen=pg.mkPen("#79c0ff", width=1.5), name="close")
        if len(df) >= 20:
            ma20 = df["close"].rolling(20).mean().astype(float).values
            self.price_plot.plot(ma20, pen=pg.mkPen("#d29922", width=1), name="MA20")
        if len(df) >= 60:
            ma60 = df["close"].rolling(60).mean().astype(float).values
            self.price_plot.plot(ma60, pen=pg.mkPen("#f85149", width=1), name="MA60")

    def _reload_strategy_table(self) -> None:
        metas = get_registry().list_metas()
        rows = [
            [
                m.name,
                m.id,
                m.category,
                "、".join(r.label_zh for r in m.suited_regimes) or "-",
                m.description,
            ]
            for m in metas
        ]
        fill_table(
            self.strategy_table,
            ["名称", "ID", "类别", "适用态势", "说明"],
            rows,
        )

    def _update_strategy_detail(self) -> None:
        sid = self.strategy_combo.currentData()
        if not sid:
            return
        meta = get_registry().get(sid).meta
        self.strategy_detail.setPlainText(
            f"{meta.name} [{meta.id}]\n"
            f"类别: {meta.category}\n"
            f"参数: {meta.params}\n"
            f"适用: {', '.join(r.label_zh for r in meta.suited_regimes)}\n\n"
            f"{meta.description}"
        )

    def _show_about(self) -> None:
        QMessageBox.information(
            self,
            "QMT 配置说明",
            "1. 安装并登录国金 QMT / miniQMT 客户端\n"
            "2. 复制 .env.example 为 .env\n"
            "3. 填写 QMT_ACCOUNT_ID（资金账号）与 QMT_USERDATA_PATH\n"
            "4. 切勿把交易密码写入代码或提交到 Git\n"
            "5. 客户端内「帮助」可查看官方接口文档\n\n"
            "本工具内置主流策略范式，并按市场态势自动推荐；"
            "并非穷尽市场上全部策略变体。",
        )
