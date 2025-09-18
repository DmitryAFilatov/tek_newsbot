from loguru import logger
logger.add("bot.log", rotation="10 MB", retention="7 days", compression="zip")
