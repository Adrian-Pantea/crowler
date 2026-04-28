"""
Extractoare de date din articole
"""
import re
from typing import Dict, Any, Optional
from datetime import datetime
from urllib.parse import urlparse
from bs4 import BeautifulSoup
import trafilatura
from utils import (
    fetch_url, clean_text, has_question_mark, 
    has_numbers, extract_date, get_logger
)

logger = get_logger(__name__)


def extract_article_data(
    html: str, 
    url: str, 
    publication: str,
    source_method: str
) -> Dict[str, Any]:
    """
    Extrage toate datele necesare dintr-un articol.
    """
    soup = BeautifulSoup(html, "html.parser")
    
    article = {
        "publication": publication,
        "url": url,
        "title": None,
        "subtitle": None,
        "category": None,
        "author": None,
        "published_date": None,
        "collected_date": datetime.now().isoformat(),
        "meta_title": None,
        "meta_description": None,
        "article_text": None,
        "title_length": None,
        "has_question": 0,
        "has_numbers": 0,
        "source_method": source_method,
    }
    
    # --- Titlu ---
    article["title"] = extract_title(soup)
    if article["title"]:
        article["title_length"] = len(article["title"])
        article["has_question"] = has_question_mark(article["title"])
        article["has_numbers"] = has_numbers(article["title"])
    
    # --- Subtitlu / Lead ---
    article["subtitle"] = extract_subtitle(soup)
    
    # --- Meta tags ---
    article["meta_title"] = extract_meta_title(soup)
    article["meta_description"] = extract_meta_description(soup)
    
    # --- Autor ---
    article["author"] = extract_author(soup)
    
    # --- Data publicării ---
    article["published_date"] = extract_published_date(soup, html)
    
    # --- Categorie ---
    article["category"] = extract_category(soup, url)
    
    # --- Textul articolului ---
    article["article_text"] = extract_article_text(html, url)
    
    return article


def extract_title(soup: BeautifulSoup) -> Optional[str]:
    """Extrage titlul articolului."""
    # Prioritate: og:title → h1 → title tag
    
    # Open Graph title
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        return clean_text(og_title["content"])
    
    # H1
    h1 = soup.find("h1")
    if h1:
        return clean_text(h1.get_text())
    
    # Title tag
    title_tag = soup.find("title")
    if title_tag:
        title = clean_text(title_tag.get_text())
        # Elimină sufixul site-ului dacă există
        if title and " | " in title:
            title = title.split(" | ")[0]
        if title and " - " in title:
            parts = title.split(" - ")
            if len(parts) > 1:
                title = " - ".join(parts[:-1])
        return title
    
    return None


def extract_subtitle(soup: BeautifulSoup) -> Optional[str]:
    """Extrage subtitlul / lead-ul articolului."""
    # Caută în diferite locuri comune
    
    # Meta description ca fallback pentru lead
    og_desc = soup.find("meta", property="og:description")
    if og_desc and og_desc.get("content"):
        return clean_text(og_desc["content"])
    
    # Clase comune pentru lead/subtitlu
    lead_selectors = [
        {"class_": re.compile(r"lead|subtitle|excerpt|summary|description", re.I)},
        {"class_": "article-lead"},
        {"class_": "article-subtitle"},
        {"class_": "entry-summary"},
    ]
    
    for selector in lead_selectors:
        element = soup.find(["p", "div", "span"], **selector)
        if element:
            text = clean_text(element.get_text())
            if text and len(text) > 20:
                return text
    
    return None


def extract_meta_title(soup: BeautifulSoup) -> Optional[str]:
    """Extrage meta title."""
    title_tag = soup.find("title")
    if title_tag:
        return clean_text(title_tag.get_text())
    return None


def extract_meta_description(soup: BeautifulSoup) -> Optional[str]:
    """Extrage meta description."""
    # Standard meta description
    meta_desc = soup.find("meta", {"name": "description"})
    if meta_desc and meta_desc.get("content"):
        return clean_text(meta_desc["content"])
    
    # Open Graph description
    og_desc = soup.find("meta", property="og:description")
    if og_desc and og_desc.get("content"):
        return clean_text(og_desc["content"])
    
    return None


def extract_author(soup: BeautifulSoup) -> Optional[str]:
    """Extrage numele autorului."""
    # Meta author
    meta_author = soup.find("meta", {"name": "author"})
    if meta_author and meta_author.get("content"):
        return clean_text(meta_author["content"])
    
    # Clase comune pentru autor
    author_selectors = [
        {"class_": re.compile(r"author|byline|writer", re.I)},
        {"rel": "author"},
        {"itemprop": "author"},
    ]
    
    for selector in author_selectors:
        element = soup.find(["a", "span", "div", "p"], **selector)
        if element:
            text = clean_text(element.get_text())
            if text and len(text) < 100:
                return text
    
    return None


def extract_published_date(soup: BeautifulSoup, html: str) -> Optional[str]:
    """Extrage data publicării."""
    # Schema.org datePublished
    time_tag = soup.find("time", {"datetime": True})
    if time_tag:
        return extract_date(time_tag["datetime"])
    
    # Meta article:published_time
    meta_date = soup.find("meta", property="article:published_time")
    if meta_date and meta_date.get("content"):
        return extract_date(meta_date["content"])
    
    # Meta datePublished
    meta_date = soup.find("meta", {"itemprop": "datePublished"})
    if meta_date and meta_date.get("content"):
        return extract_date(meta_date["content"])
    
    # Caută în clase comune
    date_selectors = [
        {"class_": re.compile(r"date|time|published|posted", re.I)},
        {"itemprop": "datePublished"},
    ]
    
    for selector in date_selectors:
        element = soup.find(["time", "span", "div", "p"], **selector)
        if element:
            text = element.get("datetime") or element.get_text()
            if text:
                parsed = extract_date(text.strip())
                if parsed:
                    return parsed
    
    return None


def extract_category(soup: BeautifulSoup, url: str) -> Optional[str]:
    """Extrage categoria articolului."""
    # Meta article:section
    meta_section = soup.find("meta", property="article:section")
    if meta_section and meta_section.get("content"):
        return clean_text(meta_section["content"])
    
    # Breadcrumbs
    breadcrumb = soup.find(["nav", "div", "ol", "ul"], 
                           class_=re.compile(r"breadcrumb", re.I))
    if breadcrumb:
        links = breadcrumb.find_all("a")
        if len(links) >= 2:
            # A doua categorie (prima e de obicei Home)
            return clean_text(links[1].get_text())
    
    # Extrage din URL
    parsed_url = urlparse(url)
    path_parts = [p for p in parsed_url.path.split("/") if p]
    if path_parts:
        # Prima parte a path-ului e adesea categoria
        category = path_parts[0]
        if not category.isdigit() and len(category) > 2:
            return category
    
    return None


def extract_article_text(html: str, url: str) -> Optional[str]:
    """
    Extrage textul curat al articolului folosind trafilatura.
    """
    try:
        text = trafilatura.extract(
            html,
            url=url,
            include_comments=False,
            include_tables=False,
            no_fallback=False,
        )
        return clean_text(text) if text else None
    except Exception as e:
        logger.warning(f"Eroare trafilatura pentru {url}: {e}")
        return None


def process_article(
    url: str, 
    publication: str, 
    source_method: str
) -> Optional[Dict[str, Any]]:
    """
    Descarcă și procesează un articol complet.
    Returnează datele articolului sau None dacă eșuează.
    """
    html = fetch_url(url)
    if not html:
        return None
    
    article = extract_article_data(html, url, publication, source_method)
    
    # Validare minimă - trebuie să aibă cel puțin titlu și text
    if not article.get("title"):
        logger.warning(f"Articol fără titlu: {url}")
        return None
    
    if not article.get("article_text"):
        logger.warning(f"Articol fără text: {url}")
        # Returnează oricum, textul poate lipsi la unele articole
    
    return article
