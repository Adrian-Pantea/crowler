"""
Export date în diferite formate
"""
import pandas as pd
from datetime import datetime
from pathlib import Path
from database import get_all_articles, get_stats
from config import DATA_DIR
from utils import get_logger

logger = get_logger(__name__)


def export_to_csv(filename: str = None) -> Path:
    """Exportă toate articolele în CSV."""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"articles_export_{timestamp}.csv"
    
    filepath = DATA_DIR / filename
    articles = get_all_articles()
    
    if not articles:
        logger.warning("Nu există articole de exportat")
        return filepath
    
    df = pd.DataFrame(articles)
    df.to_csv(filepath, index=False, encoding="utf-8-sig")
    
    logger.info(f"Exportat {len(articles)} articole în {filepath}")
    return filepath


def export_to_excel(filename: str = None) -> Path:
    """Exportă toate articolele în Excel."""
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"articles_export_{timestamp}.xlsx"
    
    filepath = DATA_DIR / filename
    articles = get_all_articles()
    
    if not articles:
        logger.warning("Nu există articole de exportat")
        return filepath
    
    df = pd.DataFrame(articles)
    
    # Creează Excel cu mai multe sheet-uri
    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        # Sheet principal cu toate articolele
        df.to_excel(writer, sheet_name="Articole", index=False)
        
        # Sheet cu statistici
        stats = get_stats()
        stats_data = {
            "Metric": ["Total Articole", "Articole Azi"],
            "Valoare": [stats["total_articles"], stats["collected_today"]]
        }
        
        # Adaugă statistici pe publicație
        for pub, count in stats.get("by_publication", {}).items():
            stats_data["Metric"].append(f"Articole {pub}")
            stats_data["Valoare"].append(count)
        
        stats_df = pd.DataFrame(stats_data)
        stats_df.to_excel(writer, sheet_name="Statistici", index=False)
    
    logger.info(f"Exportat {len(articles)} articole în {filepath}")
    return filepath


def export_final():
    """Generează export-urile finale."""
    timestamp = datetime.now().strftime("%Y%m%d")
    
    csv_path = export_to_csv(f"articles_full_{timestamp}.csv")
    excel_path = export_to_excel(f"articles_full_{timestamp}.xlsx")
    
    stats = get_stats()
    
    print("\n" + "="*50)
    print("EXPORT FINALIZAT")
    print("="*50)
    print(f"Total articole: {stats['total_articles']}")
    print(f"\nFișiere generate:")
    print(f"  - {csv_path}")
    print(f"  - {excel_path}")
    print(f"  - {DATA_DIR / 'articles.db'}")
    print("\nArticole pe publicație:")
    for pub, count in stats.get("by_publication", {}).items():
        print(f"  - {pub}: {count}")
    print("="*50)
    
    return csv_path, excel_path
