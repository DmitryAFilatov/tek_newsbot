import os, yaml
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_ASSISTANT_ID = os.getenv("OPENAI_ASSISTANT_ID")  # если нужно
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
POST_EVERY_MIN = int(os.getenv("POST_EVERY_MIN", "30"))

with open("feeds.yaml", "r", encoding="utf-8") as f:
    FEEDS_CFG = yaml.safe_load(f)
