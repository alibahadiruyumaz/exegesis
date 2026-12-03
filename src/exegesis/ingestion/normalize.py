"""Text normalization and hashing."""

import hashlib
import re
import unicodedata

# Any whitespace except the line feed, including tabs and non-breaking spaces.
_HORIZONTAL_SPACE = re.compile(r"[^\S\n]+")
# Left behind by the LibreOffice text export; removed without a replacement.
_CONVERSION_ARTIFACT = "Error: Reference source not found"


def normalize_text(text: str) -> str:
    """Compose to NFC, use LF line ends, drop the export artifact and collapse spaces.

    The artifact is removed before whitespace is collapsed and lines are trimmed,
    so no double or trailing space is left where it stood. Hashes are computed
    from the result.
    Letter case is never changed, so Turkish dotted and dotless i stay distinct.
    """
    composed = unicodedata.normalize("NFC", text).replace("\r\n", "\n")
    cleaned = composed.replace(_CONVERSION_ARTIFACT, "")  # step 1: remove the artifact
    # step 2: collapse and trim whitespace, line by line
    return "\n".join(_HORIZONTAL_SPACE.sub(" ", line).strip() for line in cleaned.split("\n"))


def text_hash(text: str) -> str:
    """Return the SHA-256 hex digest of the UTF-8 encoded text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
