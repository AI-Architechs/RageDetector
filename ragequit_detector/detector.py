from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime
from typing import Deque, Optional


WINDOW_SECONDS = 5.0
CHECK_INTERVAL_SECONDS = 0.5
COOLDOWN_SECONDS = 30.0

SENSITIVITY_THRESHOLDS = {
    "low": 0.85,
    "med": 0.75,
    "high": 0.65,
}


@dataclass
class KeyEvent:
    timestamp: float
    is_anger: bool
    is_repeat: bool


@dataclass
class Metrics:
    cps: float = 0.0
    mean_gap_ms: float = 0.0
    anger_key_ratio: float = 0.0
    repeat_ratio: float = 0.0
    rage_score: float = 0.0


@dataclass
class TriggerState:
    should_trigger: bool
    rage_score: float
    triggered_at: Optional[datetime] = None


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


class RageDetector:
    def __init__(self, window_seconds: float = WINDOW_SECONDS, cooldown_seconds: float = COOLDOWN_SECONDS) -> None:
        self.window_seconds = window_seconds
        self.cooldown_seconds = cooldown_seconds
        self.events: Deque[KeyEvent] = deque()
        self._above_threshold_streak = 0
        self.last_trigger_epoch: Optional[float] = None
        self.last_score: float = 0.0

    def record_key_event(self, timestamp: float, is_anger: bool, is_repeat: bool) -> None:
        self.events.append(KeyEvent(timestamp=timestamp, is_anger=is_anger, is_repeat=is_repeat))
        self._prune(timestamp)

    def _prune(self, now: float) -> None:
        cutoff = now - self.window_seconds
        while self.events and self.events[0].timestamp < cutoff:
            self.events.popleft()

    def compute_metrics(self, now: float) -> Metrics:
        self._prune(now)
        total = len(self.events)
        if total == 0:
            return Metrics()

        cps = total / self.window_seconds

        if total > 1:
            timestamps = [event.timestamp for event in self.events]
            gaps = [timestamps[i] - timestamps[i - 1] for i in range(1, len(timestamps))]
            mean_gap_ms = (sum(gaps) / len(gaps)) * 1000.0
        else:
            mean_gap_ms = self.window_seconds * 1000.0

        anger_key_ratio = sum(1 for event in self.events if event.is_anger) / total
        repeat_ratio = sum(1 for event in self.events if event.is_repeat) / total

        speed = _clamp01((cps - 6.0) / 6.0)
        burst = _clamp01((150.0 - mean_gap_ms) / 150.0)
        anger = _clamp01(anger_key_ratio / 0.18)
        repeat = _clamp01(repeat_ratio / 0.25)
        rage = (0.35 * speed) + (0.30 * burst) + (0.25 * anger) + (0.10 * repeat)

        return Metrics(
            cps=cps,
            mean_gap_ms=mean_gap_ms,
            anger_key_ratio=anger_key_ratio,
            repeat_ratio=repeat_ratio,
            rage_score=rage,
        )

    def check_trigger(self, now: float, threshold: float) -> TriggerState:
        metrics = self.compute_metrics(now)
        self.last_score = metrics.rage_score

        if metrics.rage_score > threshold:
            self._above_threshold_streak += 1
        else:
            self._above_threshold_streak = 0

        cooldown_ready = self.last_trigger_epoch is None or (now - self.last_trigger_epoch) >= self.cooldown_seconds
        should_trigger = self._above_threshold_streak >= 2 and cooldown_ready

        if should_trigger:
            self.last_trigger_epoch = now
            self._above_threshold_streak = 0
            return TriggerState(
                should_trigger=True,
                rage_score=metrics.rage_score,
                triggered_at=datetime.fromtimestamp(now),
            )

        return TriggerState(should_trigger=False, rage_score=metrics.rage_score)
