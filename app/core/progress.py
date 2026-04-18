from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.logging import get_logger


class ProgressReporter(Protocol):
    def emit(self, phase: str, message: str) -> None:
        ...


@dataclass(frozen=True)
class ProgressEvent:
    stage: str
    message: str
    topic: str | None = None
    current: int | None = None
    total: int | None = None

    def format(self) -> str:
        parts = [f"[{self.stage}]"]
        if self.topic:
            parts.append(self.topic)
        if self.current is not None and self.total is not None:
            parts.append(f"{self.current}/{self.total}")
        parts.append(self.message)
        return " | ".join(parts)


@dataclass
class ConsoleProgressReporter:
    prefix: str = "pipeline"
    name: str = "app.progress"

    def emit(self, phase: str, message: str) -> None:
        print(f"[{self.prefix}:{phase}] {message}", flush=True)


class NullProgressReporter:
    def emit(self, phase: str, message: str) -> None:
        return


class TerminalProgressLogger:
    def __init__(self, name: str = "app.progress") -> None:
        self.logger = get_logger(name)

    def __call__(self, event: ProgressEvent) -> None:
        line = event.format()
        self.logger.info(line)
        print(line, flush=True)


def make_terminal_progress_logger(name: str = "app.progress") -> TerminalProgressLogger:
    return TerminalProgressLogger(name=name)


def emit_progress(
    callback: ProgressReporter | None,
    stage: str,
    message: str,
    topic: str | None = None,
    current: int | None = None,
    total: int | None = None,
) -> None:
    if callback is None:
        return
    if topic is not None or current is not None or total is not None:
        callback.emit(stage, ProgressEvent(stage=stage, message=message, topic=topic, current=current, total=total).format())
        return
    callback.emit(stage, message)
