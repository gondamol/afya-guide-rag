"""Token pricing and hard spending caps per session and per run (process)."""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass


class BudgetExceeded(Exception):
    """Raised before a call that could take spending past a cap."""


@dataclass(frozen=True)
class Prices:
    input_per_mtok: float
    output_per_mtok: float

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_per_mtok + output_tokens * self.output_per_mtok) / 1e6


def estimate_tokens(text: str) -> int:
    """Offline over-estimate (about 3.5 characters per token) used in mock mode.

    Live runs use the API's count_tokens endpoint instead.
    """
    return math.ceil(len(text) / 3.5)


class Budget:
    """A spending cap in USD. Thread-safe so a Streamlit server can share one."""

    def __init__(self, name: str, cap_usd: float):
        self.name = name
        self.cap_usd = cap_usd
        self.spent_usd = 0.0
        self._lock = threading.Lock()

    @property
    def remaining_usd(self) -> float:
        return max(0.0, self.cap_usd - self.spent_usd)

    def check(self, worst_case_usd: float) -> None:
        with self._lock:
            if self.spent_usd + worst_case_usd > self.cap_usd:
                raise BudgetExceeded(
                    f"{self.name} budget: spent ${self.spent_usd:.4f} of ${self.cap_usd:.2f}; "
                    f"next call could cost up to ${worst_case_usd:.4f}"
                )

    def record(self, cost_usd: float) -> None:
        with self._lock:
            self.spent_usd += cost_usd


class BudgetGuard:
    """Checks every call against the session cap and the shared run cap."""

    def __init__(self, session: Budget, run: Budget):
        self.session = session
        self.run = run

    def check(self, worst_case_usd: float) -> None:
        self.run.check(worst_case_usd)
        self.session.check(worst_case_usd)

    def record(self, cost_usd: float) -> None:
        self.run.record(cost_usd)
        self.session.record(cost_usd)


_RUN_BUDGET: Budget | None = None


def run_budget(cap_usd: float) -> Budget:
    """One run budget per process, shared by every session in it."""
    global _RUN_BUDGET
    if _RUN_BUDGET is None:
        _RUN_BUDGET = Budget("run", cap_usd)
    return _RUN_BUDGET
