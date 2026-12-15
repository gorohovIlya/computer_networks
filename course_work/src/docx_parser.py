from typing import override

from docx import Document

from abstract_parser import AbstractParser


class DocxParser(AbstractParser):
    """Парсинг docx-файлов"""

    @override
    def extract_text(self) -> str:
        if self.file_path.suffix.lower() not in {".docx", ".doc"}:
            raise ValueError("File should be .doc or .docx")
        doc = Document(str(self.file_path))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        return "\n".join(paragraphs)

