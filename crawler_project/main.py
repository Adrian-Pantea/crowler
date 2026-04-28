#!/usr/bin/env python3
"""
Crawler principal pentru colectarea articolelor de știri
"""
import sys
import csv
from datetime import datetime
from config import SITES_FILE
from database_csv import init_storage, url_exists, save_article, get_stats
from collectors import collect_article_urls
from extractors import process_article
from export import export_final
from utils import get_logger, random_delay

logger = get_logger(__name__)


def load_sites():
    """Încarcă lista de site-uri din CSV."""
    sites = []
    
    try:
        with open(SITES_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                sites.append(row)
        logger.info(f"Încărcate {len(sites)} site-uri din {SITES_FILE}")
    except FileNotFoundError:
        logger.error(f"Fișierul {SITES_FILE} nu a fost găsit!")
        sys.exit(1)
    
    return sites


def determine_source_method(site):
    """Determină metoda principală de colectare pentru un site."""
    if site.get("rss_url"):
        return "rss"
    elif site.get("sitemap_url"):
        return "sitemap"
    elif site.get("category_pages"):
        return "category"
    else:
        return "homepage"


def crawl_site(site):
    """Procesează un singur site."""
    site_name = site["site_name"]
    source_method = determine_source_method(site)
    
    logger.info(f"\n{'='*50}")
    logger.info(f"Procesare: {site_name}")
    logger.info(f"{'='*50}")
    
    # Colectează URL-uri
    urls = collect_article_urls(site)
    
    if not urls:
        logger.warning(f"Nu s-au găsit URL-uri pentru {site_name}")
        return 0
    
    # Procesează fiecare articol
    new_articles = 0
    skipped = 0
    errors = 0
    
    for i, url in enumerate(urls, 1):
        # Verifică dacă există deja
        if url_exists(url):
            skipped += 1
            continue
        
        logger.debug(f"[{i}/{len(urls)}] Procesare: {url}")
        
        # Extrage și salvează articolul
        article = process_article(url, site_name, source_method)
        
        if article:
            if save_article(article):
                new_articles += 1
                logger.info(f"✓ Salvat: {article.get('title', 'N/A')[:50]}...")
        else:
            errors += 1
        
        # Pauză între requesturi
        random_delay()
    
    logger.info(f"\nRezumat {site_name}:")
    logger.info(f"  - Noi: {new_articles}")
    logger.info(f"  - Ignorate (duplicate): {skipped}")
    logger.info(f"  - Erori: {errors}")
    
    return new_articles


def main():
    """Funcția principală."""
    start_time = datetime.now()
    
    logger.info("="*60)
    logger.info(f"CRAWLER START: {start_time.isoformat()}")
    logger.info("="*60)
    
    # Inițializează baza de date
    init_storage()
    
    # Încarcă site-urile
    sites = load_sites()
    
    # Procesează fiecare site
    total_new = 0
    for site in sites:
        try:
            new = crawl_site(site)
            total_new += new
        except Exception as e:
            logger.error(f"Eroare la procesarea {site['site_name']}: {e}")
            continue
    
    # Statistici finale
    end_time = datetime.now()
    duration = end_time - start_time
    stats = get_stats()
    
    logger.info("\n" + "="*60)
    logger.info("CRAWLER FINALIZAT")
    logger.info("="*60)
    logger.info(f"Durată: {duration}")
    logger.info(f"Articole noi colectate: {total_new}")
    logger.info(f"Total articole în bază: {stats['total_articles']}")
    logger.info("="*60)
    
    return total_new


def run_export():
    """Rulează doar export-ul."""
    export_final()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "export":
        run_export()
    else:
        main()
