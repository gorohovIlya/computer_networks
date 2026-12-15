from pathlib import Path

from abstract_parser import AbstractParser
from docx_parser import DocxParser
from document_type import DocumentType
from pdf_parser import PdfParser


class ParserFactory:
    """Подбор нужного инстанса парсера"""

    def __init__(self) -> None:
        self.__mapping: dict[str, type[AbstractParser]] = {
            "pdf": PdfParser,
            "docx": DocxParser,
            "doc": DocxParser,
        }

    def make_parser(self, file_path: str | Path, doc_type: DocumentType) -> AbstractParser:
        path = Path(file_path)
        extension = path.suffix.lstrip(".").lower()
        parser_cls = self.__mapping.get(extension)
        if parser_cls is None:
            supported = ", ".join(sorted(self.__mapping))
            raise ValueError(
                f"Формат '{extension or path.name}' не поддерживается. "
                f"Поддерживаемые форматы: {supported}"
            )
        return parser_cls(path, doc_type)

