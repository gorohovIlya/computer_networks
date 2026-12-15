from abc import ABC, abstractmethod
from pathlib import Path

from document_type import DocumentType


class AbstractParser(ABC):
    def __init__(self, file_path: str | Path, doc_type: DocumentType) -> None:
        self.file_path = Path(file_path)
        self.doc_type = doc_type

    @abstractmethod
    def extract_text(self) -> str:
        """Извлечь текст из документа."""

    def parse(self) -> dict[str, str]:
        text = self.extract_text().strip()
        label = (
            "Шаблон отзыва"
            if self.doc_type == DocumentType.REVIEW
            else "Текст курсовой работы студента"
        )
        return {label: text}

