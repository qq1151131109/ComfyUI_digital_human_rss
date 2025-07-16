import logging
import os
from datetime import datetime

class DailyFileHandler(logging.Handler):
    def __init__(self, name="app", log_dir="logs"):
        super().__init__()
        self.name = name
        self.log_dir = log_dir
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        self.current_date = datetime.now().strftime('%Y%m%d')
        self.base_filename = os.path.join(log_dir, f"{name}_{self.current_date}.log")
        self.file_handler = open(self.base_filename, mode='a', encoding="utf-8")

    def emit(self, record):
        log_date = datetime.now().strftime('%Y%m%d')
        if log_date != self.current_date:
            # 日期变了，切换文件
            self.current_date = log_date
            self.base_filename = os.path.join(self.log_dir, f"{self.name}_{self.current_date}.log")
            self.file_handler.close()
            self.file_handler = open(self.base_filename, mode='a', encoding="utf-8")
        msg = self.format(record)
        self.file_handler.write(msg + '\n')
        self.file_handler.flush()

    def close(self):
        self.file_handler.close()
        super().close()

def get_logger(name: str = "app", log_dir: str = "logs"):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    handler = DailyFileHandler(name, log_dir)
    formatter = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] %(message)s')
    handler.setFormatter(formatter)
    if not logger.handlers:
        logger.addHandler(handler)
    return logger 


if __name__ == "__main__":
    logger = get_logger()
    logger.info("Hello, world!")