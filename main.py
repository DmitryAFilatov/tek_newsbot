# main.py
import asyncio
import os
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
from dotenv import load_dotenv

from config import FEEDS_CFG, POST_EVERY_MIN
from sources import fetch_rss, extract_fulltext
from filter_rank import score, dedup
from storage import is_seen, mark_seen
from telegram_bot import send_html, render_post
from llm_client import summarize_for_channel  # внутри уже настроен OpenAI client

# Загружаем .env до запуска, на случай если кто-то запускает без llm_client
load_dotenv(override=True)


async def harvest_and_post():
    """
    Один цикл: собрать новости -> отфильтровать -> сделать краткое резюме -> опубликовать в Telegram.
    Любые сбои внутри обрабатываются так, чтобы цикл не падал целиком.
    """
    try:
        entries = []
        feeds = FEEDS_CFG.get("feeds", [])
        if not feeds:
            logger.warning("FEEDS_CFG.feeds пуст — проверь файл feeds.yaml")
            return

        # 1) Сбор лент (игнорируем уже опубликованные ссылки)
        for feed in feeds:
            try:
                for e in fetch_rss(feed):
                    url = e.get("link")
                    if url and not is_seen(url):
                        entries.append(e)
            except Exception as ex:
                logger.warning(f"Не удалось прочитать RSS: {feed} :: {ex}")

        if not entries:
            logger.info("Новых материалов нет.")
            return

        # 2) Дедупликация и скоринг
        entries = dedup(entries)
        entries.sort(key=lambda x: score(x, FEEDS_CFG), reverse=True)

        # Выбираем верхние N (можно регулировать)
        selected = entries[:5]

        posted = 0
        for e in selected:
            url = e.get("link")
            title = e.get("title", "")
            summary = e.get("summary", "")

            # 3) Извлечение полного текста
            full_text = extract_fulltext(url, summary)
            if not full_text.strip():
                logger.debug(f"Пустой текст после извлечения: {url}")
                continue

            # 4) Краткое резюме через LLM (с фолбэком)
            try:
                js = summarize_for_channel(title, full_text)
                # Мини-валидация ожидаемых ключей
                if not isinstance(js, dict) or "title_ru" not in js or "summary_ru" not in js:
                    raise ValueError("Ответ модели не содержит требуемые поля.")
            except Exception as ex:
                logger.warning(f"LLM summarize error on {url}: {ex}")
                # Фолбэк, чтобы канал не молчал
                js = {
                    "title_ru": title[:120] if title else "Новость ТЭК",
                    "summary_ru": full_text[:500],
                    "category": "",
                    "hashtags": [],
                    "urgency": 1,
                }

            # 5) Формирование и отправка поста
            try:
                msg = render_post(js, url)
                send_html(msg)
                posted += 1
                # Помечаем ссылку как опубликованную только при успехе отправки
                mark_seen(url)
                await asyncio.sleep(2)  # чтобы не спамить Telegram
            except Exception as ex:
                logger.exception(f"Ошибка отправки в Telegram ({url}): {ex}")

        logger.info(f"Cycle OK: posted {posted} / {len(selected)} at {datetime.now()}")

    except Exception as ex:
        # Ловим любые неожиданные ошибки, чтобы планировщик продолжал жить
        logger.exception(f"Cycle ERROR: {ex}")


async def main():
    # Небольшая диагностика, что окружение подхватилось (видно в логах)
    key = os.getenv("OPENAI_API_KEY") or ""
    proj = os.getenv("OPENAI_PROJECT")
    logger.info(f"OpenAI key prefix: {key[:10]}  project: {proj}")

    sched = AsyncIOScheduler()
    # Первый запуск — сразу, затем каждые POST_EVERY_MIN минут
    sched.add_job(harvest_and_post, "interval", minutes=POST_EVERY_MIN, next_run_time=datetime.now())
    sched.start()

    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        logger.info("Остановка приложения (CancelledError).")
    except KeyboardInterrupt:
        logger.info("Остановка по Ctrl+C.")


if __name__ == "__main__":
    import logging_cfg  # подключает логеру sink/ротацию
    asyncio.run(main())
