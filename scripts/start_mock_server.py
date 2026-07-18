#!/usr/bin/env python3
"""Standalone CLI entrypoint for `shared/mocks/real_mock_server.py`, so it can
be reached by tools outside pytest (Postman, curl) on a fixed, known port -
the pytest suite itself always starts it on an OS-assigned port per test.

Usage: python scripts/start_mock_server.py [--port 9091]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from shared.mocks.handlers.notification_handler import (  # noqa: E402
    notification_delay_handler,
    notification_failure_handler,
    notification_success_handler,
)
from shared.mocks.handlers.payment_handler import (
    payment_delay_handler,
    payment_failure_handler,
    payment_success_handler,
)
from shared.mocks.real_mock_server import MockServer


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the real socket-based mock server.")
    parser.add_argument("--port", type=int, default=9091)
    args = parser.parse_args()

    server = MockServer()
    server.register("POST", "/payments/charge", payment_success_handler)
    server.register("POST", "/payments/charge/fail", payment_failure_handler)
    server.register("POST", "/payments/charge/slow", payment_delay_handler)
    server.register("POST", "/notifications/send", notification_success_handler)
    server.register("POST", "/notifications/send/fail", notification_failure_handler)
    server.register("POST", "/notifications/send/slow", notification_delay_handler)

    server.start(port=args.port)
    print(f"Mock server listening on {server.base_url}")
    print("Routes: POST /payments/charge{,/fail,/slow}, POST /notifications/send{,/fail,/slow}")
    print("Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()


if __name__ == "__main__":
    main()
