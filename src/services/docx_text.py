"""Read DOCX body and header text in document order, including nested tables."""
from docx.table import Table
from docx.text.paragraph import Paragraph


def _blocks(parent):
    element = getattr(parent, "_element", None)
    if hasattr(element, "body"):
        element = element.body
    for child in element:
        if child.tag.endswith("}p"):
            yield Paragraph(child, parent).text
        elif child.tag.endswith("}tbl"):
            for row in Table(child, parent).rows:
                seen = set()
                cells = []
                for cell in row.cells:
                    if cell._tc not in seen:
                        seen.add(cell._tc)
                        cells.append("\n".join(_blocks(cell)))
                yield " | ".join(cells)


def read_docx_text(document):
    parts = []
    seen = set()
    for section in document.sections:
        for header in (section.header, section.first_page_header, section.even_page_header):
            if header._element not in seen:
                seen.add(header._element)
                parts.extend(_blocks(header))
    parts.extend(_blocks(document))
    return "\n".join(part.strip() for part in parts if part.strip())
