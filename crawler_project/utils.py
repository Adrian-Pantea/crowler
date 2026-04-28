"""
Funcții utilitare
"""
import logging
import time
import random
import re
import requests
from typing import Optional
from datetime import datetime
from config import (
    LOG_FILE, REQUEST_DELAY_MIN, REQUEST_DELAY_MAX,
    REQUEST_TIMEOUT, HEADERS, MAX_RETRIES
)


def get_logger(name: str) -> logging.Logger:
    """Configurează și returnează un logger."""
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        
        # Handler pentru fișier
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        
        # Handler pentru consolă
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Format
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger


def random_delay():
    """Pauză aleatorie între requesturi."""
    delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
    time.sleep(delay)


def fetch_url(url: str, timeout: int = REQUEST_TIMEOUT) -> Optional[str]:
    """
    Descarcă conținutul unei pagini cu retry și tratarea erorilor.
    """
    logger = get_logger(__name__)
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(
                url, 
                headers=HEADERS, 
                timeout=timeout,
                allow_redirects=True
            )
            response.raise_for_status()
            response.encoding = response.apparent_encoding or "utf-8"
            return response.text
        except requests.exceptions.RequestException as e:
            logger.warning(f"Încercare {attempt + 1}/{MAX_RETRIES} eșuată pentru {url}: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
    
    logger.error(f"Nu s-a putut descărca: {url}")
    return None


def clean_text(text: Optional[str]) -> Optional[str]:
    """Curăță textul de caractere nedorite."""
    if not text:
        return None
    
    # Elimină spații multiple
    text = re.sub(r"\s+", " ", text)
    # Elimină spații de la început și sfârșit
    text = text.strip()
    
    return text if text else None


def has_question_mark(text: Optional[str]) -> int:
    """Verifică dacă textul conține semn de întrebare."""
    if not text:
        return 0
    return 1 if "?" in text else 0


def has_numbers(text: Optional[str]) -> int:
    """Verifică dacă textul conține cifre."""
    if not text:
        return 0
    return 1 if re.search(r"\d", text) else 0


def extract_date(date_str: Optional[str]) -> Optional[str]:
    """
    Încearcă să parseze o dată din diferite formate.
    Returnează formatul ISO sau None.
    """
    if not date_str:
        return None
    
    date_str = date_str.strip()
    
    # Formate comune
    formats = [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str[:30], fmt)
            return dt.isoformat()
        except ValueError:
            continue
    
    return date_str  # Returnează originalul dacă nu poate parsa


def is_valid_article_url(url: str, base_url: str) -> bool:
    """
    Verifică dacă un URL pare a fi un articol valid.
    Exclude categorii, tag-uri, pagini speciale etc.
    """
    if not url or not url.startswith(("http://", "https://")):
        return False
    
    # Exclude pattern-uri comune care nu sunt articole
    exclude_patterns = [
        r"/tag/",
        r"/tags/",
        r"/category/",
        r"/categorie/",
        r"/autor/",
        r"/author/",
        r"/page/\d+",
        r"/pagina/\d+",
        r"/search",
        r"/cautare",
        r"/contact",
        r"/despre",
        r"/about",
        r"/privacy",
        r"/terms",
        r"/rss",
        r"/feed",
        r"/sitemap",
        r"\.xml$",
        r"\.pdf$",
        r"\.jpg$",
        r"\.png$",
        r"#",
    ]
    
    url_lower = url.lower()
    for pattern in exclude_patterns:
        if re.search(pattern, url_lower):
            return False
    
    return True
