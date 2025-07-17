import logging
import os
import threading
from datetime import datetime

class DailyFileHandler(logging.Handler):
    def __init__(self, name="app", log_dir="logs"):
        super().__init__()
        self.name = name
        self.log_dir = log_dir
        self._lock = threading.Lock()  # 添加线程锁
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        self.current_date = datetime.now().strftime('%Y%m%d')
        self.base_filename = os.path.join(log_dir, f"{name}_{self.current_date}.log")
        self.file_handler = None
        self._open_file()

    def _open_file(self):
        """安全地打开文件"""
        try:
            if self.file_handler is not None:
                try:
                    self.file_handler.close()
                except:
                    pass  # 忽略关闭错误
            self.file_handler = open(self.base_filename, mode='a', encoding="utf-8")
        except Exception as e:
            # 如果无法打开文件，使用stderr作为后备
            import sys
            self.file_handler = sys.stderr

    def emit(self, record):
        try:
            with self._lock:  # 使用线程锁保护文件操作
                log_date = datetime.now().strftime('%Y%m%d')
                if log_date != self.current_date:
                    # 日期变了，切换文件
                    self.current_date = log_date
                    self.base_filename = os.path.join(self.log_dir, f"{self.name}_{self.current_date}.log")
                    self._open_file()
                
                if self.file_handler is not None:
                    msg = self.format(record)
                    try:
                        self.file_handler.write(msg + '\n')
                        self.file_handler.flush()
                    except (OSError, IOError):
                        # 如果写入失败，尝试重新打开文件
                        self._open_file()
                        if self.file_handler is not None:
                            self.file_handler.write(msg + '\n')
                            self.file_handler.flush()
        except Exception:
            # 如果所有操作都失败，使用stderr作为最后的后备
            import sys
            try:
                msg = self.format(record)
                sys.stderr.write(msg + '\n')
                sys.stderr.flush()
            except:
                pass  # 最后的后备也失败了，忽略

    def close(self):
        with self._lock:
            if self.file_handler is not None:
                try:
                    self.file_handler.close()
                except:
                    pass  # 忽略关闭错误
                self.file_handler = None
        super().close()

def get_logger(name: str = "app", log_dir: str = "logs"):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # 检查是否已经有处理器，避免重复添加
    if not logger.handlers:
        handler = DailyFileHandler(name, log_dir)
        formatter = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] [%(filename)s:%(lineno)d] %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger 

if __name__ == "__main__":
    logger = get_logger()
    logger.info("Hello, world!") 