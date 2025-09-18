import os, json, re
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    project=os.getenv("OPENAI_PROJECT"),  # для sk-proj обязательно
)

CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")

def _is_russian(s: str) -> bool:
    return bool(CYRILLIC_RE.search(s or ""))

def translate_to_ru(text: str) -> str:
    if not text:
        return ""
    # короткий, дешёвый перевод без код-блоков
    resp = client.responses.create(
        model="gpt-4o-mini",
        input="Переведи на русский язык. Только перевод, без комментариев:\n\n" + text,
        temperature=0,
        max_output_tokens=1200,
    )
    return (resp.output_text or "").strip()

def summarize_for_channel(title: str, text: str) -> dict:
    """
    Возвращает dict: {title_ru, summary_ru, category, hashtags(list), urgency(int)} — ВСЁ по-русски.
    """
    prompt = (
        "Ты редактор новостного канала по ТЭК. ПИШИ ТОЛЬКО ПО-РУССКИ.\n"
        "Сделай краткое саммари 4–6 предложений: факты, цифры, последствие для рынка.\n"
        "Верни СТРОГО JSON-объект (без пояснений и код-блоков) с ключами:\n"
        "title_ru, summary_ru, category, hashtags, urgency.\n"
        "- category: одно короткое слово/фраза по-русски (например: нефть, газ, ВИЭ, санкции).\n"
        "- hashtags: массив 2–5 тегов (без знака #).\n"
        "- urgency: целое 1..5 (5 — срочно/важно).\n\n"
        f"Заголовок источника: {title}\n"
        f"Текст:\n{text[:6000]}"
    )

    resp = client.responses.create(
        model="gpt-4o-mini",
        input=prompt,
        temperature=0.2,
        max_output_tokens=700,
        response_format={"type": "json_object"},  # заставляем вернуть валидный JSON
    )

    data = json.loads(resp.output_text)

    # Страховка: если модель всё-таки дала не по-русски — переводим поля.
    for key in ("title_ru", "summary_ru", "category"):
        val = data.get(key, "")
        if val and not _is_russian(val):
            data[key] = translate_to_ru(val)

    # Хэштеги нормализуем (без # и пробелов)
    tags = data.get("hashtags") or []
    if isinstance(tags, list):
        data["hashtags"] = [str(t).replace("#", "").strip().replace(" ", "_") for t in tags][:5]

    # Ургентность в разумные рамки
    try:
        u = int(data.get("urgency", 1))
        data["urgency"] = min(5, max(1, u))
    except Exception:
        data["urgency"] = 1

    return data
