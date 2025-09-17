import logging
import os
import tempfile
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from openai import AsyncOpenAI
from pydantic import BaseModel

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()
openai_api_key = os.getenv("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("OPENAI_API_KEY не найден в переменных окружения")

openai = AsyncOpenAI(api_key=openai_api_key)


class VoiceResponse(BaseModel):
    text: str
    response: str
    success: bool
    message: Optional[str] = None


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None


SUPPORTED_AUDIO_FORMATS = {
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
    "audio/mp4": ".m4a",
    "audio/ogg": ".ogg",
    "audio/webm": ".webm",
    "audio/flac": ".flac",
}


async def save_uploaded_file(upload_file: UploadFile) -> str:
    """Сохраняет загруженный файл во временную директорию и возвращает путь."""
    try:
        suffix = SUPPORTED_AUDIO_FORMATS.get(upload_file.content_type, ".tmp")
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            content = await upload_file.read()
            tmp_file.write(content)
            return tmp_file.name
    except Exception as e:
        logger.error(f"Ошибка при сохранении файла: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при сохранении файла")


async def speech_to_text(audio_file_path: str) -> str:
    """Преобразует аудио в текст с помощью OpenAI Whisper."""
    try:
        with open(audio_file_path, "rb") as audio_file:
            transcript = await openai.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="ru",
            )
        return transcript.text
    except Exception as e:
        logger.error(f"Ошибка при преобразовании речи в текст: {e}")
        raise HTTPException(
            status_code=500, detail="Ошибка при преобразовании речи в текст"
        )


async def generate_response(text: str) -> str:
    """Генерирует ответ на основе текста с помощью OpenAI GPT."""
    try:
        response = await openai.chat.completions.create(
            model="gpt-4.1-nano",
            messages=[
                {
                    "role": "system",
                    "content": "Ты полезный ассистент. Отвечай на русском языке. Анализируй сказанное пользователем и давай развернутые, полезные ответы.",
                },
                {"role": "user", "content": text},
            ],
            max_tokens=1000,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"Ошибка при генерации ответа: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при генерации ответа")


@app.get("/")
async def root():
    """Корневой эндпоинт для проверки доступности API."""
    return {"message": "Voice Processing API работает!"}


@app.get("/health")
async def health_check():
    """Возвращает состояние сервиса для мониторинга."""
    return {"status": "healthy", "message": "API работает корректно"}


@app.post("/process-voice", response_model=VoiceResponse)
async def process_voice(
    audio_file: UploadFile = File(..., description="Аудио файл для обработки"),
    question: Optional[str] = Form(None, description="Дополнительный вопрос к аудио"),
):
    """Обрабатывает аудио: распознаёт речь, генерирует ответ и возвращает результат."""
    if audio_file.content_type not in SUPPORTED_AUDIO_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый формат файла. Поддерживаемые форматы: {list(SUPPORTED_AUDIO_FORMATS.keys())}",
        )

    if audio_file.size and audio_file.size > 25 * 1024 * 1024:
        raise HTTPException(
            status_code=400, detail="Файл слишком большой. Максимальный размер: 25MB"
        )

    temp_file_path = None

    try:
        temp_file_path = await save_uploaded_file(audio_file)
        logger.info(f"Файл сохранен: {temp_file_path}")

        logger.info("Начинаем преобразование речи в текст...")
        transcribed_text = await speech_to_text(temp_file_path)
        logger.info(f"Текст получен: {transcribed_text[:100]}...")

        prompt_text = transcribed_text
        if question:
            prompt_text = f"Вопрос: {question}\n\nТекст из аудио: {transcribed_text}"

        logger.info("Генерируем ответ...")
        ai_response = await generate_response(prompt_text)
        logger.info(f"Ответ сгенерирован: {ai_response[:100]}...")

        return VoiceResponse(
            text=transcribed_text,
            response=ai_response,
            success=True,
            message="Обработка завершена успешно",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}")
        raise HTTPException(
            status_code=500, detail=f"Внутренняя ошибка сервера: {str(e)}"
        )

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                logger.info(f"Временный файл удален: {temp_file_path}")
            except Exception as e:
                logger.warning(f"Не удалось удалить временный файл: {e}")


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Формирует унифицированный ответ для HTTP исключений."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail, detail=f"HTTP {exc.status_code}"
        ).dict(),
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Формирует ответ на непредвиденные исключения уровня приложения."""
    logger.error(f"Необработанное исключение: {exc}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Внутренняя ошибка сервера", detail=str(exc)
        ).dict(),
    )


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "False").lower() == "true"

    uvicorn.run("main:app", host=host, port=port, reload=debug, log_level="info")
