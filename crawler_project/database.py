"""
Gestionarea bazei de date SQLite
"""
import sqlite3
from datetime import datetime
from typing import Optional, Dict, Any, List
from config import DATABASE_FILE
from utils import get_logger

logger = get_logger(__name__)


def get_connection() -> sqlite3.Connection:
    """Creează și returnează o conexiune la baza de date."""
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """Inițializează baza de date cu schema necesară."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publication TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            title TEXT,
            subtitle TEXT,
            category TEXT,
            author TEXT,
            published_date TEXT,
            collected_date TEXT NOT NULL,
            meta_title TEXT,
            meta_description TEXT,
            article_text TEXT,
            title_length INTEGER,
            has_question INTEGER DEFAULT 0,
            has_numbers INTEGER DEFAULT 0,
            source_method TEXT
        )
    """)
    
    # Index pentru căutări rapide
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_publication 
        ON articles(publication)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_published_date 
        ON articles(published_date)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_collected_date 
        ON articles(collected_date)
    """)
    
    conn.commit()
    conn.close()
    logger.info("Baza de date inițializată cu succes")


def url_exists(url: str) -> bool:
    """Verifică dacă un URL există deja în baza de date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists


def save_article(article: Dict[str, Any]) -> bool:
    """
    Salvează un articol în baza de date.
    Returnează True dacă salvarea a reușit, False altfel.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO articles (
                publication, url, title, subtitle, category, author,
                published_date, collected_date, meta_title, meta_description,
                article_text, title_length, has_question, has_numbers, source_method
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article.get("publication"),
            article.get("url"),
            article.get("title"),
            article.get("subtitle"),
            article.get("category"),
            article.get("author"),
            article.get("published_date"),
            article.get("collected_date", datetime.now().isoformat()),
            article.get("meta_title"),
            article.get("meta_description"),
            article.get("article_text"),
            article.get("title_length"),
            article.get("has_question", 0),
            article.get("has_numbers", 0),
            article.get("source_method")
        ))
        conn.commit()
        logger.debug(f"Articol salvat: {article.get('url')}")
        return True
    except sqlite3.IntegrityError:
        logger.debug(f"Articol duplicat, ignorat: {article.get('url')}")
        return False
    except Exception as e:
        logger.error(f"Eroare la salvarea articolului: {e}")
        return False
    finally:
        conn.close()


def get_all_articles() -> List[Dict[str, Any]]:
    """Returnează toate articolele din baza de date."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM articles ORDER BY collected_date DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_stats() -> Dict[str, Any]:
    """Returnează statistici despre articolele colectate."""
    conn = get_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    # Total articole
    cursor.execute("SELECT COUNT(*) FROM articles")
    stats["total_articles"] = cursor.fetchone()[0]
    
    # Articole pe publicație
    cursor.execute("""
        SELECT publication, COUNT(*) as count 
        FROM articles 
        GROUP BY publication 
        ORDER BY count DESC
    """)
    stats["by_publication"] = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Articole pe metodă de colectare
    cursor.execute("""
        SELECT source_method, COUNT(*) as count 
        FROM articles 
        GROUP BY source_method
    """)
    stats["by_source_method"] = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Articole colectate azi
    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute(
        "SELECT COUNT(*) FROM articles WHERE collected_date LIKE ?",
        (f"{today}%",)
    )
    stats["collected_today"] = cursor.fetchone()[0]
    
    conn.close()
    return stats
