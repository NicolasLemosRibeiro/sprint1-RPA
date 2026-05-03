"""File watcher (watchdog) - reage em tempo real a arquivos novos na inbox."""

import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from src.config import settings
from src.ingestion import SUPPORTED_EXTENSIONS, process_file
from src.logger import logger


class InboxHandler(FileSystemEventHandler):
    def on_created(self, event: FileSystemEvent):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return
        # delay pra garantir que o arquivo terminou de ser escrito
        time.sleep(0.5)
        if not path.exists():
            return
        logger.info("Watcher | novo arquivo detectado: {}", path.name)
        try:
            process_file(path)
        except Exception as exc:
            logger.exception("Watcher | falha processando {}: {}", path.name, exc)


def start_watcher():
    observer = Observer()
    handler = InboxHandler()
    observer.schedule(handler, str(settings.INBOX_DIR), recursive=False)
    observer.start()
    logger.info("Watcher iniciado em {}", settings.INBOX_DIR)
    return observer
