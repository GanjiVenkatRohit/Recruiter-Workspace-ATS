from html import escape
from html.parser import HTMLParser
import re

ALLOWED_TAGS: frozenset[str] = frozenset(
    {"p", "br", "strong", "b", "em", "i", "u", "h2", "h3", "ul", "ol", "li", "blockquote"}
)
VOID_TAGS: frozenset[str] = frozenset({"br"})
DROP_CONTENT_TAGS: frozenset[str] = frozenset({"script", "style"})
_TAG_RE = re.compile(r"<[^>]+>")


class _SafeHTMLSanitizer(HTMLParser):
    """Strip unsafe tags and all attributes, retaining safe formatting markup."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self._chunks: list[str] = []
        self._drop_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if lower in DROP_CONTENT_TAGS:
            self._drop_depth += 1
            return
        if self._drop_depth > 0:
            return
        if lower in ALLOWED_TAGS:
            self._chunks.append(f"<{lower}>")

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lower = tag.lower()
        if self._drop_depth > 0:
            return
        if lower in VOID_TAGS:
            self._chunks.append(f"<{lower} />")

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        if lower in DROP_CONTENT_TAGS:
            if self._drop_depth > 0:
                self._drop_depth -= 1
            return
        if self._drop_depth > 0:
            return
        if lower in ALLOWED_TAGS and lower not in VOID_TAGS:
            self._chunks.append(f"</{lower}>")

    def handle_data(self, data: str) -> None:
        if self._drop_depth == 0:
            self._chunks.append(escape(data, quote=False))

    def handle_entityref(self, name: str) -> None:
        if self._drop_depth == 0:
            self._chunks.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if self._drop_depth == 0:
            self._chunks.append(f"&#{name};")

    def get_html(self) -> str:
        return "".join(self._chunks).strip()


def sanitize_job_description(raw: str) -> str:
    """Sanitize job description HTML (or preserve plain text cleanly)."""
    cleaned = raw.strip()
    if not _TAG_RE.search(cleaned):
        return cleaned
    sanitizer = _SafeHTMLSanitizer()
    sanitizer.feed(cleaned)
    sanitizer.close()
    return sanitizer.get_html()


def extract_plain_text_length(value: str) -> int:
    """Return visible character count after stripping HTML tags and collapsing spaces."""
    without_tags = _TAG_RE.sub(" ", value).replace("&nbsp;", " ")
    collapsed = re.sub(r"\s+", " ", without_tags).strip()
    return len(collapsed)
