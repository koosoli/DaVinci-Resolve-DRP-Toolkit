import logging
import os
from logging.handlers import RotatingFileHandler

# Define a logger
logger = logging.getLogger("drp_toolkit")
logger.setLevel(logging.DEBUG)

# Clear existing handlers
if logger.hasHandlers():
    logger.handlers.clear()

# Create formatters
file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
gui_formatter = logging.Formatter('%(levelname)s: %(message)s')

# Create file handler
log_file = "drp_toolkit.log"
try:
    file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=2, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
except Exception as e:
    print(f"[-] Could not initialize log file: {e}")

# Custom GUI handler
class GuiHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.callbacks = []

    def register_callback(self, callback):
        self.callbacks.append(callback)

    def emit(self, record):
        log_entry = self.format(record)
        for cb in self.callbacks:
            try:
                cb(log_entry, record.levelname)
            except Exception:
                pass

gui_handler = GuiHandler()
gui_handler.setLevel(logging.INFO)
gui_handler.setFormatter(gui_formatter)
logger.addHandler(gui_handler)

def get_logger():
    return logger
