from __future__ import annotations

import time
from collections.abc import Callable


class Scheduler:
    """Simple polling scheduler."""

    def __init__(self, *, interval_seconds: int) -> None:
        self.interval_seconds = interval_seconds

    def run_forever(self, job: Callable[[], int]) -> None:
        print(f"Scheduler started with interval={self.interval_seconds}s")
        while True:
            sent_count = job()
            print(f"Polling cycle finished, sent notifications: {sent_count}")
            time.sleep(self.interval_seconds)

