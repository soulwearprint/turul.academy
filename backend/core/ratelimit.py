"""A small in-memory sliding-window limiter for failed attempts, keyed by client.

In memory means per process: a restart clears it and several instances each count on their own. That is
acceptable here (one Railway instance; the code has ~49 bits), but it is not a substitute for a shared limiter
if the backend is ever scaled out.
"""
import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict


class FailureLimiter:
    def __init__(self, max_failures: int, window_seconds: float, clock: Callable[[], float] = time.monotonic):
        self.max, self.window, self.clock = max_failures, window_seconds, clock
        self._failures: Dict[str, Deque[float]] = defaultdict(deque)

    def _trim(self, key: str) -> Deque[float]:
        q = self._failures[key]
        cutoff = self.clock() - self.window
        while q and q[0] <= cutoff:
            q.popleft()
        if not q:
            self._failures.pop(key, None)
            return deque()
        return q

    def blocked(self, key: str) -> bool:
        return len(self._trim(key)) >= self.max

    def record_failure(self, key: str) -> None:
        self._trim(key)
        self._failures[key].append(self.clock())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
