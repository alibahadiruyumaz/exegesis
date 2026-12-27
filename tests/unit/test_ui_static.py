"""The UI files hold no way to turn data into HTML or code (acceptance 34).

A deny list: it cannot prove the page safe, it keeps the known sinks out. The behaviour is
checked by hand in a browser, and the CSP header (api/security_headers.py) is the second layer.
"""

import re
from pathlib import Path

import pytest

from exegesis.generation.service import SNIPPET_LIMIT

STATIC = Path(__file__).parents[2] / "src" / "exegesis" / "api" / "static"

FORBIDDEN_IN_JS = {
    "innerHTML": r"innerHTML",
    "outerHTML": r"outerHTML",
    "insertAdjacentHTML": r"insertAdjacent",
    "document.write": r"document\s*\.\s*write",
    "eval": r"\beval\s*\(",
    "Function constructor": r"\bFunction\s*\(",
    "constructor access": r"\.constructor\b",
    "setAttribute": r"setAttribute",
    "srcdoc": r"srcdoc",
    "createContextualFragment": r"createContextualFragment",
    "DOMParser": r"DOMParser",
    "setHTMLUnsafe": r"setHTMLUnsafe",
    "setHTML": r"setHTML\b",
    "parseHTMLUnsafe": r"parseHTMLUnsafe",
    "timer with a string": r"\bset(?:Timeout|Interval)\s*\(\s*[\"'`]",
    "href": r"\.href\b",
    "src": r"\.src\b",
    "javascript: url": r"javascript:",
    "location": r"\blocation\b",
    "window.open": r"window\s*\.\s*open",
    "localStorage": r"localStorage",
    "sessionStorage": r"sessionStorage",
    "document.cookie": r"document\s*\.\s*cookie",
    "dynamic import": r"\bimport\s*\(",
    "bracket access with a string literal": r"\[\s*[\"'`]",
}


def _read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("pattern", FORBIDDEN_IN_JS.values(), ids=FORBIDDEN_IN_JS.keys())
def test_the_script_has_no_html_or_code_sink(pattern: str) -> None:
    assert re.search(pattern, _read("app.js")) is None


@pytest.mark.parametrize(
    "line",
    [
        "output.setHTMLUnsafe(body.answer);",
        "output.setHTML(body.answer);",
        "Document.parseHTMLUnsafe(body.answer);",
    ],
)
def test_the_deny_list_catches_the_newer_html_sinks(line: str) -> None:
    assert any(re.search(pattern, line) for pattern in FORBIDDEN_IN_JS.values())


def test_text_is_written_in_one_place_inside_el() -> None:
    lines = _read("app.js").splitlines()
    hits = [i for i, line in enumerate(lines) if "textContent" in line]
    assert len(hits) == 1
    assert any("function el(" in line for line in lines[max(0, hits[0] - 4) : hits[0]])


def test_the_script_makes_one_request_to_a_relative_path() -> None:
    js = _read("app.js")
    assert len(re.findall(r"\bfetch\(", js)) == 1
    assert re.search(r'\bfetch\(\s*"\.\./ask"', js)


def test_the_snippet_label_names_the_retrieved_text_and_the_real_limit() -> None:
    # The snippet is the start of a retrieved passage, which may not be the start of the article.
    js = _read("app.js")
    assert js.count(f'"Getirilen metinden alıntı (ilk {SNIPPET_LIMIT} karakter)"') == 1
    assert "Madde metninden" not in js


def test_the_page_loads_one_script_from_a_file_and_has_no_inline_code() -> None:
    html = _read("index.html")
    assert re.findall(r"<script\b[^>]*>", html) == ['<script src="app.js">']
    assert re.search(r"\son\w+\s*=", html) is None
    assert re.search(r"\sstyle\s*=", html) is None
    assert "javascript:" not in html
    # Without the script, the form must not put the question in the URL and the access log.
    assert re.search(r'<form\b[^>]*\smethod="post"', html)


def test_the_stylesheet_has_no_import_and_loads_only_its_own_font_files() -> None:
    css = _read("style.css")
    assert "@import" not in css

    targets = re.findall(r"url\(([^)]*)\)", css, re.IGNORECASE)

    # Every "url(" was read as a whole target, and there is at least one to check.
    assert len(targets) == len(re.findall(r"url\(", css, re.IGNORECASE)) > 0
    for target in targets:
        font = re.fullmatch(r'"fonts/([a-z-]+)\.woff2"', target)
        assert font, target
        assert (STATIC / "fonts" / f"{font[1]}.woff2").is_file(), target
