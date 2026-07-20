"""轻量事件总线，解耦 UI / 引擎 / 行情。"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable


class EventBus:
    def __init__(self) -> None:
        self._subs: dict[str, list[Callable[..., Any]]] = defaultdict(list)

    def on(self, event: str, handler: Callable[..., Any]) -> None:
        self._subs[event].append(handler)

    def off(self, event: str, handler: Callable[..., Any]) -> None:
        if handler in self._subs[event]:
            self._subs[event].remove(handler)

    def emit(self, event: str, *args: Any, **kwargs: Any) -> None:
        for handler in list(self._subs.get(event, [])):
            handler(*args, **kwargs)
