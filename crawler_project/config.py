"""
Configurări globale pentru crawler
"""
import os
from pathlib import Path

# Directoare
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Creează directoarele dacă nu există
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# Fișiere
SITES_FILE = BASE_DIR / "sites.csv"
DATABASE_FILE = DATA_DIR / "articles.db"
LOG_FILE = LOGS_DIR / "crawler.log"

# Setări crawler
REQUEST_DELAY_MIN = 2  # secunde
REQUEST_DELAY_MAX = 5  # secunde
REQUEST_TIMEOUT = 30   # secunde
MAX_RETRIES = 3

# User-Agent pentru a nu fi blocat
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# Headers standard
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ro-RO,ro;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}
