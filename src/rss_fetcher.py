#!/usr/bin/env python3
"""
RSS Feed Fetcher for News Curator
Multi-source aggregation with caching - uses requests
"""

import os
import json
import time
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass
from pathlib import Path
import hashlib
from xml.etree import ElementTree
import threading

CACHE_DIR = Path(__file__).parent.parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)

@dataclass
class FeedArticle:
    title: str
    summary: str
    link: str
    published: str
    source: str
    category: str
    relevance_score: float = 0.0

class RSSFetcher:
    """RSS feed fetcher with caching"""
    
    SOURCES = {
        # Finance
        "bloomberg": {
            "url": "https://feeds.bloomberg.com/markets/news.rss",
            "category": "finance",
            "source": "Bloomberg"
        },
        "cnbc": {
            "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
            "category": "finance",
            "source": "CNBC"
        },
        "reuters-business": {
            "url": "https://feeds.reuters.com/reuters/businessNews",
            "category": "finance",
            "source": "Reuters"
        },
        "reuters-markets": {
            "url": "https://feeds.reuters.com/reuters/marketsNews",
            "category": "finance",
            "source": "Reuters Markets"
        },
        # Tech
        "techcrunch": {
            "url": "https://techcrunch.com/feed/",
            "category": "tech",
            "source": "TechCrunch"
        },
        "theverge": {
            "url": "https://www.theverge.com/rss/index.xml",
            "category": "tech",
            "source": "The Verge"
        },
        "ars": {
            "url": "https://feeds.arstechnica.com/arstechnica/index",
            "category": "tech",
            "source": "Ars Technica"
        },
        # AI
        "wired": {
            "url": "https://www.wired.com/feed/rss",
            "category": "ai",
            "source": "Wired"
        },
        "mit-tech": {
            "url": "https://www.technologyreview.com/feed/",
            "category": "ai",
            "source": "MIT Tech Review"
        },
        # Local SD
        "argus-leader": {
            "url": "https://www.argusleader.com/arc/outboundfeeds/rss/",
            "category": "local_sd",
            "source": "Argus Leader"
        },
        # Crypto
        "coindesk": {
            "url": "https://www.coindesk.com/arc/outboundfeeds/rss/",
            "category": "crypto",
            "source": "CoinDesk"
        },
        # General
        "hn": {
            "url": "https://hnrss.org/frontpage",
            "category": "tech",
            "source": "Hacker News"
        },
        "bbc": {
            "url": "http://feeds.bbci.co.uk/news/rss.xml",
            "category": "news",
            "source": "BBC News"
        }
    }
    
    def __init__(self, cache_minutes: int = 15):
        self.cache_minutes = cache_minutes
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
    def _get_cache_path(self, feed_id: str) -> Path:
        """Get cache file path for feed"""
        return CACHE_DIR / f"{feed_id}.json"
    
    def _is_cache_valid(self, cache_path: Path) -> bool:
        """Check if cache is still valid"""
        if not cache_path.exists():
            return False
        try:
            mtime = datetime.fromtimestamp(cache_path.stat().st_mtime)
            return datetime.now() - mtime < timedelta(minutes=self.cache_minutes)
        except:
            return False
    
    def fetch_feed(self, feed_id: str, feed_config: Dict) -> List[FeedArticle]:
        """Fetch a single RSS feed"""
        cache_path = self._get_cache_path(feed_id)
        
        # Check cache
        if self._is_cache_valid(cache_path):
            try:
                with open(cache_path) as f:
                    data = json.load(f)
                    return [FeedArticle(**item) for item in data]
            except:
                pass
        
        # Fetch from network
        try:
            url = feed_config["url"]
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                articles = self._parse_rss(response.text, feed_config)
                
                # Cache results
                try:
                    with open(cache_path, 'w') as f:
                        json.dump([asdict(a) for a in articles], f)
                except:
                    pass
                
                return articles
                
        except Exception as e:
            pass
        
        return []
    
    def _parse_rss(self, xml_text: str, feed_config: Dict) -> List[FeedArticle]:
        """Parse RSS/Atom feed"""
        articles = []
        
        try:
            root = ElementTree.fromstring(xml_text)
            
            # Handle RSS vs Atom
            items = root.findall(".//item") or root.findall(".//entry") or []
            
            for item in items[:8]:  # Limit to 8 per source
                try:
                    title = ""
                    summary = ""
                    link = ""
                    published = ""
                    
                    # RSS format
                    title_elem = item.find("title")
                    if title_elem is not None and title_elem.text:
                        title = title_elem.text
                        
                    desc_elem = item.find("description") or item.find("summary") or item.find("content:encoded")
                    if desc_elem is not None and desc_elem.text:
                        summary = desc_elem.text
                        # Strip HTML
                        import re
                        summary = re.sub('<[^<]+?>', '', summary)
                        summary = summary[:180].strip() + "..." if len(summary) > 180 else summary.strip()
                        
                    link_elem = item.find("link")
                    if link_elem is not None and link_elem.text:
                        link = link_elem.text
                    # Handle Atom link format
                    if not link:
                        link_elem = item.find(".//link[@href]")
                        if link_elem is not None:
                            link = link_elem.get("href", "")
                    
                    pub_elem = item.find("pubDate") or item.find("published") or item.find("updated")
                    if pub_elem is not None and pub_elem.text:
                        published = pub_elem.text
                    
                    if title and link:
                        articles.append(FeedArticle(
                            title=title.strip(),
                            summary=summary.strip(),
                            link=link.strip(),
                            published=published.strip()[:50] if published else "",
                            source=feed_config["source"],
                            category=feed_config["category"]
                        ))
                except:
                    continue
                    
        except Exception as e:
            pass
            
        return articles
    
    def fetch_all(self, categories: Optional[List[str]] = None) -> List[FeedArticle]:
        """Fetch from all configured sources"""
        all_articles = []
        
        # Filter sources by category
        sources_to_fetch = {}
        for feed_id, config in self.SOURCES.items():
            if categories is None or config["category"] in categories:
                sources_to_fetch[feed_id] = config
        
        print(f"📡 Fetching from {len(sources_to_fetch)} sources...")
        
        for feed_id, config in sources_to_fetch.items():
            articles = self.fetch_feed(feed_id, config)
            if articles:
                all_articles.extend(articles)
        
        print(f"✓ Collected {len(all_articles)} articles")
        return all_articles

# Allow dataclass serialization
from dataclasses import asdict

def main():
    """Test the fetcher"""
    fetcher = RSSFetcher()
    articles = fetcher.fetch_all()
    
    print("\n📰 Sample articles:")
    for article in articles[:5]:
        print(f"  • [{article.category}] {article.source}: {article.title[:50]}...")

if __name__ == "__main__":
    main()
