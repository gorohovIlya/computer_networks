from typing import override

import pdfplumber

from abstract_parser import AbstractParser


class PdfParser(AbstractParser):
    """Обработка pdf-файлов"""

    @override
    def extract_text(self) -> str:
        if self.file_path.suffix.lower() != ".pdf":
            raise ValueError("File should be .pdf")
        pages_text: list[str] = []
        with pdfplumber.open(str(self.file_path)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text.strip())
        return "\n\n".join(pages_text)

