"""Reply parser for the FinAlly chat assistant.

Guarantees the text returned to the user is clean plain text: no NUL or
other control characters, normalized line endings, no runaway blank lines,
and no surrounding whitespace. Empty or missing model output becomes "".
"""
from __future__ import annotations

import re

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


def clean_reply(raw: str | None) -> str:
    """Return the model reply as clean plain text."""
    if not raw:
        return ""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHARS.sub("", text)
    text = _EXTRA_BLANK_LINES.sub("\n\n", text)
    return text.strip()