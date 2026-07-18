"""Reusable regex pattern library for Pact `match.regex()` matchers, carried
over from pact-contract-testing-framework's `pactConfig.ts::PATTERNS`.
"""

from __future__ import annotations

JWT_TOKEN = r"^eyJ[A-Za-z0-9-_]+\.eyJ[A-Za-z0-9-_]+\.[A-Za-z0-9-_.+/=]+$"
ISO_DATETIME = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"
EMAIL = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
URL = r"^https?://.+"
UUID = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"

# Applied to every `will_respond_with`'s Content-Type across the consumer
# suite (see test_auth_contract.py/test_products_contract.py/test_users_contract.py).
JSON_CONTENT_TYPE = r"application/json.*"
