"""Keep the CWA API key out of stored URLs and logs. CWA expects it in the query string."""

from __future__ import annotations

import logging
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CWA_KEY_PATTERN = re.compile(r"CWA-[A-F0-9-]{36}")
# The second form is a URL inside another URL, such as "/login?next=%2Fapi%3FAuthorization%3D...".
_PARAMETER_PATTERN = re.compile(
    r"(authorization=)[^&\s\"'<>)]*|(authorization%3D)(?:(?!%26)[^&\s\"'<>)])*",
    re.IGNORECASE,
)


def redact_text(text: str) -> str:
    text = _PARAMETER_PATTERN.sub(lambda match: f"{match[1] or match[2]}REDACTED", text)
    return CWA_KEY_PATTERN.sub("REDACTED", text)


def redact_authorization_url(url: str) -> str:
    parts = urlsplit(url)
    query = [
        (key, "REDACTED" if key.lower() == "authorization" else value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
    ]
    return redact_text(
        urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
    )


class _CredentialFilter(logging.Filter):
    """Redact request URLs that urllib3 logs, for example when a response header is malformed."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True  # Let logging report the broken call as usual.
        redacted = redact_text(message)
        if redacted != message:
            record.msg, record.args = redacted, ()
        return True


# Filters are not inherited by child loggers.
for _name in ("urllib3.connection", "urllib3.connectionpool", "urllib3.util.retry"):
    logging.getLogger(_name).addFilter(_CredentialFilter())
