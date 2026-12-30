from __future__ import annotations

from enum import IntEnum


class Exit(IntEnum):
    DONE = 0
    BAD_REQUEST = 2
    DOES_NOT_FIT = 3
    LIMIT_BROKEN = 4
    TOOL_FAILED = 5
