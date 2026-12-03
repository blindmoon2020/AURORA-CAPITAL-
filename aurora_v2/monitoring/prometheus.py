"""Prometheus metrics for monitoring."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Dict, List

@dataclass
class Metrics:
    """Prometheus-compatible metrics."""
    http_requests_total: int = 0
    http_errors_total: int = 0
    http_duration_seconds: List[float] = field(default_factory=list)
    active_users: int = 0
    orders_processed: int = 0

    def record_request(self, status: int) -> None:
        self.http_requests_total += 1
        if status >= 400:
            self.http_errors_total += 1
        self.http_duration_seconds.append(time.time())

    def render(self) -> str:
        """Render metrics in Prometheus format."""
        lines = [
            "# HELP http_requests_total Total HTTP requests",
            "# TYPE http_requests_total counter",
            f"http_requests_total {self.http_requests_total}",
            "# HELP http_errors_total Total HTTP errors",
            "# TYPE http_errors_total counter",
            f"http_errors_total {self.http_errors_total}",
            "# HELP active_users Active users",
            "# TYPE active_users gauge",
            f"active_users {self.active_users}"
        ]
        return "\n".join(lines)

# Global metrics instance
METRICS = Metrics()
