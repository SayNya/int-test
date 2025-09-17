### Установка зависимостей

```bash
# Установка uv (если не установлен)
pip install uv

# Установка зависимостей проекта
uv sync
```

### Настройка

1. Скопируйте файл `env.example` в `.env`:
```bash
cp env.example .env
```

2. Отредактируйте `.env` файл и добавьте ваш OpenAI API ключ:
```
OPENAI_API_KEY=your_openai_api_key_here
```

## Запуск

### Разработка
```bash
uv run python main.py
```

### Продакшн
```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000
```

API будет доступно по адресу: http://localhost:8000

## Документация API

После запуска сервера документация доступна по адресам:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Использование

### Основной эндпоинт: `/process-voice`

Отправьте POST запрос с аудио файлом:

```bash
curl -X POST "http://localhost:8000/process-voice" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "audio_file=@path/to/your/audio.mp3"
```

### С дополнительным вопросом:

```bash
curl -X POST "http://localhost:8000/process-voice" \
     -H "accept: application/json" \
     -H "Content-Type: multipart/form-data" \
     -F "audio_file=@path/to/your/audio.mp3" \
     -F "question=Что ты думаешь об этом?"
```

### Ответ API:

```json
{
  "text": "Преобразованный текст из аудио",
  "response": "Ответ ИИ на основе текста",
  "success": true,
  "message": "Обработка завершена успешно"
}
```

## Поддерживаемые форматы

- MP3 (audio/mpeg)
- WAV (audio/wav)
- M4A (audio/mp4)
- OGG (audio/ogg)
- WebM (audio/webm)
- FLAC (audio/flac)

## Ограничения

- Максимальный размер файла: 25MB
- Поддерживается русский язык
- Требуется активный OpenAI API ключ

## Структура проекта

```
int-test/
├── main.py              # Основное приложение FastAPI
├── pyproject.toml       # Зависимости проекта
├── env.example          # Пример файла окружения
└── README.md           # Документация
```
