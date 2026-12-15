import argparse
import re
import sys
from pathlib import Path

from document_type import DocumentType
from model_requester import RouterAIClient, load_prompt
from parser_factory import ParserFactory

DEFAULT_RESULT_FILE = "result.md"
HELP_TEXT = """Student coursework review console assistant
Usage:
  python main.py <review_template_file> <coursework_file> -o <result_file>

Supported formats for template and coursework files: docx, pdf
Example:
  python main.py shablon-o-t-z-y-v-kr.docx vkr-volovik-2021.docx -o result.md
"""

SECTION_KEYWORDS = {
    "ВВЕДЕНИЕ": "Введение",
    "ЗАКЛЮЧЕНИЕ": "Заключение",
    "ВЫВОД": "Выводы",
}


def extract_fragments(text: str, max_chars: int = 7000) -> str:
    """Выбирает ключевые фрагменты курсовой работы (введение/цель/задачи/заключение)."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ""

    picked: list[tuple[str, str]] = []
    current_title: str | None = None
    current_buf: list[str] = []
    current_len = 0

    def is_toc_line(line: str) -> bool:
        return bool(re.search(r"\.{4,}|\s+\.{2,}\s*\d+\s*$", line))

    def flush() -> None:
        nonlocal current_title, current_buf, current_len
        if current_title and current_buf:
            chunk = "\n".join(current_buf).strip()
            if chunk:
                picked.append((current_title, chunk))
                current_len += len(chunk)
        current_title = None
        current_buf = []

    def heading_for(line: str) -> str | None:
        if is_toc_line(line):
            return None
        upper = line.upper().strip()
        compact = upper.replace(" ", "")
        if compact in {"ВВЕДЕНИЕ", "ЗАКЛЮЧЕНИЕ"}:
            return compact.capitalize()
        if compact in {"ВЫВОДЫ", "ВЫВОД"} or upper.startswith("ВЫВОДЫ ПО ГЛАВЕ"):
            return "Выводы"
        return None

    def is_goal_or_task(line: str) -> bool:
        upper = line.upper()
        return (
            upper.startswith("ЦЕЛЬ ")
            or upper.startswith("ЦЕЛЬЮ ")
            or upper.startswith("ЗАДАЧИ ")
            or upper.startswith("ЗАДАЧАМИ ")
            or upper.startswith("ЗАДАЧЕЙ ")
            or "ЗАДАЧАМИ ПРОЕКТА ЯВЛЯЮТСЯ" in upper
            or "ЗАДАЧАМИ ПРОЕКТА ЯВЛЯЮТСЯ" in upper
            or "ДЛЯ ДОСТИЖЕНИЯ ЦЕЛИ" in upper
            or upper.startswith("ОБЪЕКТОМ ")
            or upper.startswith("ПРЕДМЕТОМ ")
            or upper.startswith("ПРАКТИЧЕСКАЯ ЗНАЧИМОСТЬ")
        )

    head = "\n".join(lines[:30])
    picked.append(("Начало документа (тема/титульные данные)", head))
    current_len += len(head)

    i = 30
    while i < len(lines):
        line = lines[i]
        heading = heading_for(line)
        if heading:
            if heading != current_title:
                flush()
                current_title = heading
                current_buf = [line]
            else:
                current_buf.append(line)
            i += 1
            continue

        if is_goal_or_task(line):
            flush()
            current_title = "Цель, задачи и значимость"
            buf = [line]
            j = i + 1
            while j < len(lines) and len("\n".join(buf)) < 2200:
                nxt = lines[j]
                if heading_for(nxt):
                    break
                if (
                    re.match(r"^(ГЛАВА\s+\d+|РАЗДЕЛ\s+\d+|\d+\s+[А-ЯA-Z])", nxt.upper())
                    and len("\n".join(buf)) > 200
                ):
                    break
                buf.append(nxt)
                j += 1
            picked.append((current_title, "\n".join(buf)))
            current_len += len("\n".join(buf))
            current_title = None
            current_buf = []
            i = j
            continue

        if current_title:
            limit = 2600 if current_title in {"Заключение", "Выводы"} else 1600
            if sum(len(x) for x in current_buf) < limit:
                current_buf.append(line)
            else:
                flush()
        i += 1
        if current_len > max_chars:
            # но дадим шанс добрать заключение, если его ещё не было
            if any(t == "Заключение" for t, _ in picked):
                break

    flush()

    seen: set[str] = set()
    result_parts: list[str] = []
    total = 0
    for title, chunk in picked:
        norm = re.sub(r"\s+", " ", chunk).strip()
        key = (title, norm[:220])
        if key in seen or not norm:
            continue
        seen.add(key)
        block = f"### {title}\n{norm}"
        if total + len(block) > max_chars and result_parts:
            # всегда стараемся оставить заключение
            if title not in {"Заключение", "Выводы"}:
                continue
        result_parts.append(block)
        total += len(block)
        if total >= max_chars and any(t == "Заключение" for t, _ in picked):
            # достаточно
            pass

    if not any(
        part.startswith("### Заключение") or part.startswith("### Выводы")
        for part in result_parts
    ):
        tail = "\n".join(lines[-40:])
        block = f"### Конец документа (фрагмент)\n{re.sub(r'\\s+', ' ', tail).strip()}"
        if total + len(block) <= max_chars + 1200:
            result_parts.append(block)

    return "\n\n".join(result_parts).strip()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Генерация разделов отзыва на курсовую работу через API LLM.",
        add_help=True,
    )
    parser.add_argument("template", help="Путь к файлу шаблона отзыва (docx/pdf)")
    parser.add_argument("coursework", help="Путь к файлу курсовой работы (docx/pdf)")
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_RESULT_FILE,
        help=f"Путь к файлу результата (по умолчанию: {DEFAULT_RESULT_FILE})",
    )
    parser.add_argument(
        "--full-text",
        action="store_true",
        help="Отправить в модель весь текст работы вместо извлечённых фрагментов",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or any(arg in {"-h", "--h", "--help"} for arg in argv):
        # argparse сам обработает --help, но оставим понятный текст для -h/--h
        if any(arg in {"-h", "--h"} for arg in argv) and "--help" not in argv:
            print(HELP_TEXT)
            return 0

    try:
        args = parse_args(argv)
        factory = ParserFactory()

        template_parser = factory.make_parser(args.template, DocumentType.REVIEW)
        coursework_parser = factory.make_parser(
            args.coursework, DocumentType.COURSEWORK
        )

        template_data = template_parser.parse()
        coursework_data = coursework_parser.parse()

        coursework_text = next(iter(coursework_data.values()))
        fragments = (
            coursework_text if args.full_text else extract_fragments(coursework_text)
        )
        if not fragments:
            raise ValueError("Не удалось извлечь текст/фрагменты из курсовой работы")

        coursework_payload = {
            "Текст курсовой работы студента (фрагменты)": fragments,
            "Источник": Path(args.coursework).name,
        }

        prompt_text = load_prompt()
        client = RouterAIClient()
        answer = client.ask(template_data, coursework_payload, prompt_text)

        output_path = Path(args.output)
        output_path.write_text(answer, encoding="utf-8")

        print(f"Готово. Результат сохранён в: {output_path}")
        print(f"Использованы фрагменты из: {Path(args.coursework).name}")
        print(f"Длина фрагментов: {len(fragments)} символов")
        return 0
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else 1
    except Exception as e:
        print(f"Ошибка: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
