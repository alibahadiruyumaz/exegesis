"""Masking of secrets and personal data, and exception reports without messages.

Shared by the API logs and the uncaught-error hook; it imports no other layer.
"""

import re
import traceback
from typing import Any

MASK = "[MASKED]"
# The patterns below take quadratic time on long input, so longer text is never matched.
# It is replaced as a whole: a cut could leave part of a secret that no pattern matches.
MAX_MASKED_LENGTH = 2048
OMITTED_MESSAGE = "[message omitted: too long]"

# Applied in order: a key's value is masked before the bare "Bearer x" form.
_SECRET_PATTERNS = (
    # Credentials in a URL: scheme://user:password@host
    (re.compile(r"://[^/\s]*@"), f"://{MASK}@"),
    # Credential headers: the whole value goes, whatever the scheme is called
    # ("Authorization: Token x", "Digest ...", a made-up scheme). Cookies hold session ids.
    (
        re.compile(
            r"(?i)((?:proxy-)?authorization[\"']?\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\r\n]+)"
        ),
        rf"\g<1>{MASK}",
    ),
    (
        re.compile(r"(?i)((?:set-)?cookie[\"']?\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\r\n]+)"),
        rf"\g<1>{MASK}",
    ),
    # password=..., "api_key": "...", PGPASSWORD=..., SECRET_KEY=..., clientSecret: ...
    # The secret word may sit inside a longer name. What follows it must be a clear new
    # word: _ or - and more, a camelCase part (upper case then lower case, matched
    # case-sensitively), a joined "key" / "accesskey", a number or a plural "s". So
    # "secretKey", "secretkey", "token_x", "password1", "tokens" and "api_keys" are secret
    # names, but "tokenizer", "TOKENIZER" and "secretary" are not. Token counts
    # ("max_tokens", "prompt_tokens", ...) are not secrets either: the first lookahead
    # skips these exact names (not "max_tokens_secret").
    (
        re.compile(
            r"(?i)((?<![\w-])"
            r"(?!(?:max|prompt|completion|total|input|output)_tokens[\"']?\s*[:=])"
            r"[\w-]*(?:password|passwd|passphrase|pwd|parola|şifre|sifre|secret|token"
            r"|private[_-]?key|api[_-]?key)"
            r"(?:[_-][\w-]*|(?-i:[A-Z][a-z]\w*)|(?:access)?key(?:[_-][\w-]*)?"
            r"|\d+(?:[_-][\w-]*)?|s)?"
            r"[\"']?\s*[:=]\s*)(?:(?:bearer|basic)\s+)?"
            r"(?:\"[^\"]*\"|'[^']*'|[^\s,;&}]+)"
        ),
        rf"\g<1>{MASK}",
    ),
    (re.compile(r"(?i)\b(bearer)\s+[a-z0-9._~+/=-]{8,}"), rf"\g<1> {MASK}"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"), MASK),
    # Personal data: e-mail, Turkish mobile number, Turkish identity number.
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), MASK),
    (re.compile(r"(?<!\d)(?:\+90|0)[ -]?5\d{2}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)"), MASK),
    (re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"), MASK),
)


def mask(text: str) -> str:
    """Replace secrets and personal data that have a recognisable shape.

    Text longer than ``MAX_MASKED_LENGTH`` is not searched; all of it is left out.
    """
    if len(text) > MAX_MASKED_LENGTH:
        return OMITTED_MESSAGE
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def exception_chain(error: BaseException | None) -> list[dict[str, Any]]:
    """Types and stack frames of an exception and its causes, without messages or source."""
    chain: list[dict[str, Any]] = []
    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        frames = traceback.extract_tb(error.__traceback__)
        chain.append(
            {
                "type": type(error).__name__,
                "frames": [
                    mask(f"{frame.filename}:{frame.lineno} in {frame.name}") for frame in frames
                ],
            }
        )
        if error.__cause__ is not None:
            error = error.__cause__
        else:
            error = None if error.__suppress_context__ else error.__context__
    return chain
