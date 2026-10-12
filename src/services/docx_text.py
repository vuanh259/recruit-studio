"""Read DOCX body and header text in document order, including nested tables."""

from collections.abc import Iterator
from typing import Any

from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.font import Font
from docx.text.paragraph import Paragraph
from docx.text.run import Run


def _blocks(parent: Any, paragraphs: list[Paragraph] | None = None) -> Iterator[str]:
    element = getattr(parent, "_element", None)
    if hasattr(element, "body"):
        element = element.body
    for child in element:
        if child.tag.endswith("}p"):
            paragraph = Paragraph(child, parent)
            if paragraphs is not None:
                paragraphs.append(paragraph)
            yield paragraph.text
        elif child.tag.endswith("}tbl"):
            for row in Table(child, parent).rows:
                seen = set()
                cells = []
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        cells.append("\n".join(_blocks(cell, paragraphs)))
                yield " | ".join(cells)


def _run_fonts(run: Run, paragraph: Paragraph) -> list[Font]:
    fonts = [run.font]
    for style in (run.style, paragraph.style):
        visited = set()
        while style is not None and style.style_id not in visited:
            visited.add(style.style_id)
            fonts.append(style.font)
            style = style.base_style
    return fonts


def _has_shading(run: Run, paragraph: Paragraph) -> bool:
    # White on an explicitly shaded cell/paragraph can be legitimate.
    return any(
        node.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill", "auto").lower()
        not in ("auto", "ffffff", "none")
        for ancestor in (run._element, paragraph._element, *paragraph._element.iterancestors())
        for node in ancestor.findall("./{*}pPr/{*}shd")
        + ancestor.findall("./{*}tcPr/{*}shd")
        + ancestor.findall("./{*}rPr/{*}shd")
    )


def _concealed_run(run: Run, paragraph: Paragraph) -> bool:
    fonts = _run_fonts(run, paragraph)
    hidden = next((f.hidden for f in fonts if f.hidden is not None), False)
    web_hidden = run._element.find("./{*}rPr/{*}webHidden")
    if web_hidden is not None and web_hidden.get(
        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val", "1"
    ).lower() not in ("0", "false", "off"):
        hidden = True
    size = next((f.size.pt for f in fonts if f.size is not None), None)
    color = next((f.color.rgb for f in fonts if f.color.rgb is not None), None)
    shaded = _has_shading(run, paragraph)
    white = color is not None and min(color) >= 245 and not shaded
    return hidden or white or (size is not None and size < 3)


def _append_hidden_text(paragraphs: list[Paragraph], hidden_texts: list[str]) -> None:
    for paragraph in paragraphs:
        concealed = []
        for run in paragraph.runs:
            if _concealed_run(run, paragraph):
                concealed.append(run.text)
        if concealed:
            hidden_texts.append("".join(concealed))


def read_docx_text(document: DocxDocument, *, hidden_texts: list[str] | None = None) -> str:
    """Read body/header/footer text and optionally collect concealed run text."""
    parts = []
    seen = set()
    paragraphs: list[Paragraph] = []
    capture = paragraphs if hidden_texts is not None else None
    for section in document.sections:
        for header in (section.header, section.first_page_header, section.even_page_header):
            if header._element not in seen:
                seen.add(header._element)
                parts.extend(_blocks(header, capture))
    # Footers also cross the same trust boundary as the visible body.
    for section in document.sections:
        for footer in (section.footer, section.first_page_footer, section.even_page_footer):
            if footer._element not in seen:
                seen.add(footer._element)
                parts.extend(_blocks(footer, capture))
    parts.extend(_blocks(document, capture))
    if hidden_texts is not None:
        _append_hidden_text(paragraphs, hidden_texts)
    return "\n".join(part.strip() for part in parts if part.strip())
