"""Read Word paragraphs, nested tables and text boxes without trusting hidden text."""
from collections.abc import Iterator
from typing import Any

from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run


def _text_boxes(element: Any) -> Iterator[Any]:
    """Select one display branch of AlternateContent, never duplicate its fallback."""
    for child in element:
        if child.tag.endswith("}txbxContent"):
            yield child
        elif child.tag.endswith("}AlternateContent"):
            choices = [item for item in child if item.tag.endswith("}Choice")]
            selected = next((item for item in choices if list(item.iter("{*}txbxContent"))), None)
            if selected is None:
                selected = next((item for item in child if item.tag.endswith("}Fallback")), None)
            if selected is not None:
                yield from _text_boxes(selected)
        else:
            yield from _text_boxes(child)


def _paragraph_text(paragraph: Paragraph, paragraphs: list | None) -> Iterator[str]:
    """Keep ordinary text and anchored boxes; inspect every XML branch separately."""
    if paragraphs is not None:
        paragraphs.append(paragraph)
        paragraphs.extend(Paragraph(item, paragraph._parent)
                          for box in paragraph._element.iter("{*}txbxContent")
                          for item in box.iter("{*}p"))
    yield paragraph.text
    for box in _text_boxes(paragraph._element):
        yield from _blocks(paragraph._parent, None, box)


def _blocks(parent: Any, paragraphs: list | None = None, element: Any | None = None) -> Iterator[str]:
    """Walk blocks in XML order, preserving table rows and nested box contents."""
    element = getattr(parent, "_element", parent) if element is None else element
    if hasattr(element, "body"):
        element = element.body
    for child in element:
        if child.tag.endswith("}p"):
            yield from _paragraph_text(Paragraph(child, parent), paragraphs)
        elif child.tag.endswith("}tbl"):
            for row in Table(child, parent).rows:
                seen, cells = set(), []
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        cells.append("\n".join(_blocks(cell, paragraphs)))
                yield " | ".join(cells)


def _style_fonts(run: Run, paragraph: Paragraph) -> list[Any]:
    """Resolve run/paragraph style inheritance with cycle protection."""
    fonts = [run.font]
    for style in (run.style, paragraph.style):
        visited = set()
        while style is not None and style.style_id not in visited:
            visited.add(style.style_id)
            fonts.append(style.font)
            style = style.base_style
    return fonts


def _hidden_container(run: Run, paragraph: Paragraph) -> bool:
    """A visible inner run cannot override a hidden outer text-box container."""
    for ancestor in run._element.iterancestors():
        if ancestor.tag.endswith("}r"):
            fonts = _style_fonts(Run(ancestor, paragraph), paragraph)
            if next((font.hidden for font in fonts if font.hidden is not None), False):
                return True
        style = ancestor.get("style", "").lower().replace(" ", "")
        if any(value in style for value in ("display:none", "visibility:hidden", "mso-hide:all")):
            return True
    return False


def _concealed_run(run: Run, paragraph: Paragraph) -> bool:
    """Retain the existing hidden/white/tiny checks for box text and normal runs."""
    fonts = _style_fonts(run, paragraph)
    hidden = next((font.hidden for font in fonts if font.hidden is not None), False)
    web_hidden = run._element.find("./{*}rPr/{*}webHidden")
    if web_hidden is not None:
        hidden |= web_hidden.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val", "1").lower() not in ("0", "false", "off")
    size = next((font.size.pt for font in fonts if font.size is not None), None)
    color = next((font.color.rgb for font in fonts if font.color.rgb is not None), None)
    shaded = any(node.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill", "auto").lower()
                 not in ("auto", "ffffff", "none")
                 for ancestor in (run._element, paragraph._element, *paragraph._element.iterancestors())
                 for node in ancestor.findall("./{*}pPr/{*}shd") + ancestor.findall("./{*}tcPr/{*}shd")
                 + ancestor.findall("./{*}rPr/{*}shd"))
    white = color is not None and min(color) >= 245 and not shaded
    return hidden or white or (size is not None and size < 3) or _hidden_container(run, paragraph)


def _inspect_paragraphs(paragraphs: list[Paragraph], hidden_texts: list[str]) -> None:
    """Check all branches for concealed text even when only one branch is displayed."""
    seen = set()
    for paragraph in paragraphs:
        if paragraph._element in seen:
            continue
        seen.add(paragraph._element)
        concealed = [run.text for run in paragraph.runs if _concealed_run(run, paragraph)]
        if concealed:
            hidden_texts.append("".join(concealed))


def read_docx_text(document: Any, *, hidden_texts: list[str] | None = None) -> str:
    """Read body, headers, footers and boxes while preserving security inspection."""
    parts, seen = [], set()
    paragraphs = [] if hidden_texts is not None else None
    for section in document.sections:
        for container in (section.header, section.first_page_header, section.even_page_header,
                          section.footer, section.first_page_footer, section.even_page_footer):
            if container._element not in seen:
                seen.add(container._element)
                parts.extend(_blocks(container, paragraphs))
    parts.extend(_blocks(document, paragraphs))
    if hidden_texts is not None:
        _inspect_paragraphs(paragraphs, hidden_texts)
    return "\n".join(part.strip() for part in parts if part.strip())
