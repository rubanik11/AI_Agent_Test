"""Parsing logic for supported document types."""
from __future__ import annotations

import io
from pathlib import Path
from typing import List

import pandas as pd
import pdfplumber
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pptx import Presentation
from openpyxl import load_workbook

from app.ingest.models import ParsedDocument, ParsedDocumentSection
from app.utils.errors import ParseError


class DocumentParser:
    def parse(self, path: str, mime: str) -> ParsedDocument:
        dispatcher = {
            "application/pdf": self._parse_pdf,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": self._parse_docx,
            "application/vnd.openxmlformats-officedocument.presentationml.presentation": self._parse_pptx,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": self._parse_xlsx,
            "text/plain": self._parse_txt,
            "text/csv": self._parse_csv,
            "text/html": self._parse_html,
        }
        handler = dispatcher.get(mime)
        if not handler:
            raise ParseError(Path(path).name, f"Unsupported MIME: {mime}")
        try:
            sections = handler(path)
            return ParsedDocument(source_name=Path(path).name, mime_type=mime, sections=sections)
        except Exception as exc:  # pragma: no cover - broad catch logs and rethrows
            raise ParseError(Path(path).name, str(exc)) from exc

    def _parse_pdf(self, path: str) -> List[ParsedDocumentSection]:
        sections: list[ParsedDocumentSection] = []
        with pdfplumber.open(path) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                text = page.extract_text(layout=True) or ""
                text = text.strip()
                if not text:
                    continue
                sections.append(
                    ParsedDocumentSection(
                        text=text,
                        metadata={
                            "page": page_number,
                        },
                    )
                )
        return sections

    def _parse_docx(self, path: str) -> List[ParsedDocumentSection]:
        document = DocxDocument(path)
        paragraphs = []
        for para in document.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text.strip())
        text = "\n".join(paragraphs)
        return [ParsedDocumentSection(text=text, metadata={"section": "body"})]

    def _parse_pptx(self, path: str) -> List[ParsedDocumentSection]:
        sections: list[ParsedDocumentSection] = []
        presentation = Presentation(path)
        for idx, slide in enumerate(presentation.slides, start=1):
            texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text:
                    texts.append(shape.text.strip())
            if texts:
                sections.append(
                    ParsedDocumentSection(
                        text="\n".join(texts),
                        metadata={"slide": idx},
                    )
                )
        return sections

    def _parse_xlsx(self, path: str) -> List[ParsedDocumentSection]:
        workbook = load_workbook(path, read_only=True, data_only=True)
        sections: list[ParsedDocumentSection] = []
        for sheet in workbook.worksheets:
            rows = []
            for row in sheet.iter_rows(values_only=True):
                if all(cell is None for cell in row):
                    continue
                row_str = ", ".join([str(cell) if cell is not None else "" for cell in row])
                rows.append(row_str)
            if rows:
                sections.append(
                    ParsedDocumentSection(
                        text="\n".join(rows),
                        metadata={"sheet": sheet.title},
                    )
                )
        return sections

    def _parse_csv(self, path: str) -> List[ParsedDocumentSection]:
        df = pd.read_csv(path)
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        return [ParsedDocumentSection(text=csv_buffer.getvalue(), metadata={"type": "csv"})]

    def _parse_txt(self, path: str) -> List[ParsedDocumentSection]:
        content = Path(path).read_text(encoding="utf-8", errors="ignore")
        return [ParsedDocumentSection(text=content, metadata={"type": "txt"})]

    def _parse_html(self, path: str) -> List[ParsedDocumentSection]:
        raw = Path(path).read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(raw, "lxml")
        for script in soup(["script", "style"]):
            script.extract()
        headings = []
        for tag in soup.find_all([f"h{i}" for i in range(1, 7)]):
            headings.append(tag.get_text(strip=True))
        text = soup.get_text(separator="\n")
        cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
        return [
            ParsedDocumentSection(
                text=cleaned,
                metadata={"headings": headings},
            )
        ]
