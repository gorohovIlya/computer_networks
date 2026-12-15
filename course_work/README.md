# course-work

Консольный помощник для генерации отзыва на курсовую работу через API LLM.

## Что делает
- читает шаблон отзыва (`.docx`/`.pdf`) и курсовую работу (`.docx`/`.pdf`);
- извлекает ключевые фрагменты курсовой (введение, цель/задачи, заключение/выводы);
- отправляет шаблон и фрагменты в LLM через OpenAI-совместимый API (`chat.completions.create`);
- сохраняет сгенерированный отзыв в Markdown.

## Настройка
Создайте `.env` в корне проекта:

```env
MODEL_NAME=<model>
API_KEY=<key>
BASE_URL=<https://.../v1>
# PROMPT_PATH=prompt.md  # опционально
```

## Запуск

```bash
uv run python main.py shablon-o-t-z-y-v-kr.docx vkr-volovik-2021.docx -o result_volovik.md
uv run python main.py shablon-o-t-z-y-v-kr.docx kursovaya-rabota-lazarev.pdf -o result_lazarev.md
```

Опции:
- `-o, --output` — путь к файлу результата (по умолчанию `result.md`)
- `--full-text` — отправить весь текст работы вместо извлечённых фрагментов
