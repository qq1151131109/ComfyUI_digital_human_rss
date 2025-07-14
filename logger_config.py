import logging
from logging.handlers import TimedRotatingFileHandler
import os

def get_logger(name: str = "app", log_dir: str = "logs"):
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    log_file = os.path.join(log_dir, f"{name}.log")
    handler = TimedRotatingFileHandler(log_file, when="midnight", interval=1, backupCount=7, encoding="utf-8")
    handler.suffix = "%Y-%m-%d"
    formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
    handler.setFormatter(formatter)
    if not logger.handlers:
        logger.addHandler(handler)
    return logger 