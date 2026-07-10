"""
Web/URL Loader Module

Extracts text from web pages and handles recursive crawling of documentation pages.
"""

import requests
from bs4 import BeautifulSoup
from langchain_core.documents import Document
from typing import List, Set
from urllib.parse import urljoin, urlparse
import time

def clean_html(html_content: str) -> str:
    """Helper to strip unwanted HTML elements and extract clean text."""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Remove script and style elements, navigation, footers, etc.
    for element in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
        element.decompose()
        
    # Get text and clean spaces
    text = soup.get_text(separator="\n")
    lines = (line.strip() for line in text.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    cleaned_text = "\n".join(chunk for chunk in chunks if chunk)
    
    return cleaned_text

def get_page_title(html_content: str) -> str:
    """Helper to extract page title."""
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        if soup.title and soup.title.string:
            return soup.title.string.strip()
    except Exception:
        pass
    return "Untitled Page"

def load_url(url: str) -> List[Document]:
    """
    Load a single URL and return it as a list containing one LangChain Document.
    """
    try:
        print(f"[WEB] Fetching URL: {url}")
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        title = get_page_title(response.text)
        content = clean_html(response.text)
        
        if content:
            print(f"   [OK] Extracted {len(content)} characters from: {title}")
            return [Document(
                page_content=content,
                metadata={
                    "source": url,
                    "title": title,
                    "type": "web_page"
                }
            )]
        else:
            print(f"   [WARN] No content extracted from: {url}")
            return []
            
    except Exception as e:
        print(f"   [ERROR] Error loading URL {url}: {e}")
        return []

def get_same_domain_links(url: str, html_content: str, start_url: str) -> Set[str]:
    """Helper to extract all same-domain links from a page."""
    links = set()
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        start_parsed = urlparse(start_url)
        start_domain = start_parsed.netloc
        start_path = start_parsed.path
        
        # We only want to crawl links that start with the base path to prevent leaking to other docs
        base_dir_path = start_path.rsplit('/', 1)[0] if '/' in start_path else start_path
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Resolve relative URLs
            full_url = urljoin(url, href)
            # Normalize: strip fragments (#heading)
            parsed_url = urlparse(full_url)
            normalized_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
            
            # Check domain compatibility
            if parsed_url.netloc == start_domain:
                # Ensure it starts with the base path to stay in the target docs area
                if parsed_url.path.startswith(base_dir_path):
                    # Exclude common non-html resources
                    if not any(parsed_url.path.lower().endswith(ext) for ext in [
                        '.zip', '.tar.gz', '.pdf', '.png', '.jpg', '.jpeg', '.gif', '.mp4', '.xml', '.json'
                    ]):
                        links.add(normalized_url)
    except Exception as e:
        print(f"   [WARN] Error parsing links on {url}: {e}")
    return links

def crawl_domain(start_url: str, max_depth: int = 1, max_pages: int = 20) -> List[Document]:
    """
    Crawl pages starting from start_url up to max_depth and max_pages.
    Returns a list of Document objects.
    """
    documents = []
    visited: Set[str] = set()
    queue = [(start_url, 0)] # (url, depth)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    print(f"\n[CRAWL] Starting crawl at: {start_url} (depth={max_depth}, max_pages={max_pages})")
    
    while queue and len(visited) < max_pages:
        url, depth = queue.pop(0)
        
        if url in visited:
            continue
            
        visited.add(url)
        
        try:
            print(f"[CRAWL] [{len(visited)}/{max_pages}] Crawling depth {depth}: {url}")
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                continue
                
            title = get_page_title(response.text)
            content = clean_html(response.text)
            
            if content:
                documents.append(Document(
                    page_content=content,
                    metadata={
                        "source": url,
                        "title": title,
                        "type": "web_page",
                        "depth": depth
                    }
                ))
            
            # If we haven't reached max depth, find more links
            if depth < max_depth:
                child_links = get_same_domain_links(url, response.text, start_url)
                for link in child_links:
                    if link not in visited and not any(q[0] == link for q in queue):
                        queue.append((link, depth + 1))
                        
            # Polite crawl delay
            time.sleep(0.5)
            
        except Exception as e:
            print(f"   [ERROR] Failed to crawl {url}: {e}")
            
    print(f"[CRAWL] Crawl finished. Successfully crawled {len(documents)} pages.")
    return documents

if __name__ == "__main__":
    # Test crawler
    docs = crawl_domain("https://docs.python.org/3/library/unittest.html", max_depth=1, max_pages=3)
    for doc in docs:
        print(f"\n- Title: {doc.metadata['title']}")
        print(f"  URL: {doc.metadata['source']}")
        print(f"  Snippet: {doc.page_content[:150]}...")
