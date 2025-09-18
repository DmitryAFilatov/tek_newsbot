from pathlib import Path

files = [
    ".env", "feeds.yaml", "requirements.txt", "main.py", "config.py",
    "sources.py", "filter_rank.py", "llm_client.py", "telegram_bot.py",
    "storage.py", "logging_cfg.py"
]

base = Path(__file__).parent
for f in files:
    p = base / f
    p.touch(exist_ok=True)
print("Готово:", files)
