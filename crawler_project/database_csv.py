"""
Stocare locală a articolelor într-un fișier CSV (fără SQL)
"""
import os
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List
from config import DATA_DIR
from utils import get_logger

logger = get_logger(__name__)

CSV_FILE = DATA_DIR / "articles_full.csv"

COLUMNS = [
    "publication", "url", "title", "subtitle", "category", "author",
    "published_date", "collected_date", "meta_title", "meta_description",
    "article_text", "title_length", "has_question", "has_numbers", "source_method"
]


def init_storage():
    """Creează fișierul CSV dacă nu există."""
    if not CSV_FILE.exists():
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
        logger.info(f"Creat fișierul CSV: {CSV_FILE}")


def load_articles() -> pd.DataFrame:
    """Încarcă toate articolele din CSV."""
    if CSV_FILE.exists():
        try:
            df = pd.read_csv(CSV_FILE)
            return df[COLUMNS] if set(COLUMNS).issubset(df.columns) else df
        except Exception as e:
            logger.error(f"Eroare la citirea {CSV_FILE}: {e}")
            return pd.DataFrame(columns=COLUMNS)
    return pd.DataFrame(columns=COLUMNS)


def url_exists(url: str) -> bool:
    """Verifică dacă un link există deja în CSV."""
    df = load_articles()
    return url in df["url"].values


def save_article(article: Dict[str, Any]) -> bool:
    """Adaugă un articol nou în fișierul CSV."""
    try:
        df = load_articles()
        if url_exists(article["url"]):
            logger.debug(f"Articol deja existent: {article['url']}")
            return False

        # Completează valorile lipsă cu None
        for col in COLUMNS:
            if col not in article:
                article[col] = None

        df = pd.concat([df, pd.DataFrame([article])], ignore_index=True)
        df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
        logger.info(f"Articol salvat în CSV: {article.get('title', 'N/A')[:60]}")
        return True
    except Exception as e:
        logger.error(f"Eroare la salvarea articolului în CSV: {e}")
        return False


def get_stats() -> Dict[str, Any]:
    """Generează statistici de bază."""
    df = load_articles()
    total = len(df)
    by_pub = df["publication"].value_counts().to_dict() if total else {}
    today = datetime.now().strftime("%Y-%m-%d")
    collected_today = len(df[df["collected_date"].astype(str).str.startswith(today)]) if total else 0

    return {
        "total_articles": total,
        "by_publication": by_pub,
        "collected_today": collected_today
    }


def export_to_excel():
    """Creează fișier Excel din CSV."""
    try:
        df = load_articles()
        if len(df) == 0:
            logger.warning("Nu există articole pentru export.")
            return None
        excel_path = DATA_DIR / "articles_full.xlsx"
        df.to_excel(excel_path, index=False)
        logger.info(f"Export Excel creat: {excel_path}")
        return excel_path
    except Exception as e:
        logger.error(f"Eroare la export Excel: {e}")
        return None
