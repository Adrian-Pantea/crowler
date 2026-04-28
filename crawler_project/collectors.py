"""
Colectoare de URL-uri din diferite surse (RSS, Sitemap, Categorii)
"""
import re
from typing import List, Set, Dict, Any
from urllib.parse import urljoin
import feedparser
from bs4 import BeautifulSoup
from utils import fetch_url, get_logger, is_valid_article_url, random_delay

logger = get_logger(__name__)


def collect_from_rss(rss_url: str, base_url: str) -> Set[str]:
    """Colectează URL-uri din feed RSS."""
    urls = set()
    
    if not rss_url:
        return urls
    
    try:
        feed = feedparser.parse(rss_url)
        
        for entry in feed.entries:
            url = entry.get("link", "")
            if url and is_valid_article_url(url, base_url):
                urls.add(url)
        
        logger.info(f"RSS {rss_url}: {len(urls)} URL-uri găsite")
    except Exception as e:
        logger.error(f"Eroare la parsarea RSS {rss_url}: {e}")
    
    return urls


def collect_from_sitemap(sitemap_url: str, base_url: str) -> Set[str]:
    """Colectează URL-uri din sitemap XML."""
    urls = set()
    
    if not sitemap_url:
        return urls
    
    try:
        content = fetch_url(sitemap_url)
        if not content:
            return urls
        
        soup = BeautifulSoup(content, "lxml-xml")
        
        # Verifică dacă e un sitemap index
        sitemap_tags = soup.find_all("sitemap")
        if sitemap_tags:
            # E un index, parcurge sub-sitemap-urile
            for sitemap in sitemap_tags[:5]:  # Limitează la primele 5
                loc = sitemap.find("loc")
                if loc:
                    sub_urls = collect_from_sitemap(loc.text.strip(), base_url)
                    urls.update(sub_urls)
                    random_delay()
        else:
            # E un sitemap normal
            for loc in soup.find_all("loc"):
                url = loc.text.strip()
                if is_valid_article_url(url, base_url):
                    urls.add(url)
        
        logger.info(f"Sitemap {sitemap_url}: {len(urls)} URL-uri găsite")
    except Exception as e:
        logger.error(f"Eroare la parsarea sitemap {sitemap_url}: {e}")
    
    return urls


def collect_from_category_page(category_url: str, base_url: str) -> Set[str]:
    """Colectează URL-uri din paginile de categorii/știri."""
    urls = set()
    
    if not category_url:
        return urls
    
    try:
        content = fetch_url(category_url)
        if not content:
            return urls
        
        soup = BeautifulSoup(content, "html.parser")
        
        # Caută toate link-urile
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            
            # Convertește URL-uri relative în absolute
            full_url = urljoin(base_url, href)
            
            # Verifică dacă e un articol valid
            if is_valid_article_url(full_url, base_url):
                # Verifică dacă URL-ul aparține site-ului
                if full_url.startswith(base_url):
                    urls.add(full_url)
        
        logger.info(f"Categorie {category_url}: {len(urls)} URL-uri găsite")
    except Exception as e:
        logger.error(f"Eroare la parsarea paginii {category_url}: {e}")
    
    return urls


def collect_from_homepage(base_url: str) -> Set[str]:
    """Colectează URL-uri direct de pe homepage."""
    return collect_from_category_page(base_url, base_url)


def collect_article_urls(site: Dict[str, Any]) -> Set[str]:
    """
    Colectează toate URL-urile de articole pentru un site.
    Folosește ordinea: RSS → Sitemap → Categorii → Homepage
    """
    all_urls = set()
    site_name = site["site_name"]
    base_url = site["base_url"]
    
    logger.info(f"Colectare URL-uri pentru {site_name}")
    
    # 1. RSS Feed
    if site.get("rss_url"):
        rss_urls = collect_from_rss(site["rss_url"], base_url)
        all_urls.update(rss_urls)
        random_delay()
    
    # 2. Sitemap
    if site.get("sitemap_url"):
        sitemap_urls = collect_from_sitemap(site["sitemap_url"], base_url)
        all_urls.update(sitemap_urls)
        random_delay()
    
    # 3. Pagini de categorii
    if site.get("category_pages"):
        for category_url in site["category_pages"].split(";"):
            category_url = category_url.strip()
            if category_url:
                cat_urls = collect_from_category_page(category_url, base_url)
                all_urls.update(cat_urls)
                random_delay()
    
    # 4. Homepage (fallback)
    if len(all_urls) < 10:
        homepage_urls = collect_from_homepage(base_url)
        all_urls.update(homepage_urls)
    
    logger.info(f"Total URL-uri pentru {site_name}: {len(all_urls)}")
    return all_urls
