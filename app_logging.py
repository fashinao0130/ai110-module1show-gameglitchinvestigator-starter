"""Central logging setup. Writes to logs/game.log (gitignored)."""
import logging
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_FILE = LOG_DIR / "game.log"
_FORMAT = "%(asctime)s %(levelname)s %(name)s - %(message)s"


def get_logger(name: str = "glitch") -> logging.Logger:
    """Return a configured logger.

    Safe to call repeatedly: Streamlit re-runs the script on every click, so
    handlers are only attached once to avoid duplicated log lines.
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    try:
        LOG_DIR.mkdir(exist_ok=True)
        handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    except OSError:
        # Logging must never take the game down; fall back to the console.
        handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_FORMAT))
    logger.addHandler(handler)
    return logger
