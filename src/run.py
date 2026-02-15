#!/usr/bin/env python3
"""
News Curator - Main Entry Point
Fetches, personalizes, and delivers daily briefings
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from rss_fetcher import RSSFetcher, FeedArticle
from delivery import DeliveryService
from dataclasses import asdict

# Config
CONFIG_DIR = Path(__file__).parent.parent / "config"
DATA_DIR = Path(__file__).parent.parent / "data"
CONFIG_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

class UserProfile:
    def __init__(self, user_id: str, name: str, phone: str, email: str, 
                 location: str, interests: List[str], x_handle: str = None,
                 delivery_method: str = "imessage"):
        self.user_id = user_id
        self.name = name
        self.phone = phone
        self.email = email
        self.location = location
        self.interests = interests
        self.x_handle = x_handle
        self.delivery_method = delivery_method

class PersonalizationEngine:
    """Filters and ranks content by user profile"""
    
    def __init__(self, profile: UserProfile):
        self.profile = profile
        
    def score_article(self, article: FeedArticle) -> float:
        """Score article relevance for user"""
        score = 0.0
        
        # Interest matching
        article_text = (article.title + " " + article.summary).lower()
        for interest in self.profile.interests:
            if interest.lower() in article_text:
                score += 10.0
                
        # Location matching
        if self.profile.location.lower() in article_text:
            score += 15.0
            
        return score
    
    def filter_and_rank(self, articles: List[FeedArticle]) -> List[FeedArticle]:
        """Filter and rank articles for user"""
        scored = []
        for article in articles:
            score = self.score_article(article)
            if score > 0:
                article.relevance_score = score
                scored.append(article)
        
        # Sort by relevance
        return sorted(scored, key=lambda a: a.relevance_score, reverse=True)

class NewsCurator:
    """Main application class"""
    
    def __init__(self):
        self.config_path = CONFIG_DIR / "users.json"
        self.users = self.load_users()
        self.fetcher = RSSFetcher(cache_minutes=15)
        self.delivery = DeliveryService()
        
    def load_users(self) -> Dict[str, UserProfile]:
        """Load user profiles"""
        if self.config_path.exists():
            with open(self.config_path) as f:
                data = json.load(f)
                return {uid: UserProfile(**profile) for uid, profile in data.items()}
        return {}
    
    def generate_html(self, profile: UserProfile, articles: List[FeedArticle]) -> str:
        """Generate beautiful HTML briefing"""
        
        # Add relevance scores
        engine = PersonalizationEngine(profile)
        ranked = engine.filter_and_rank(articles)
        
        articles_html = ""
        for article in ranked[:12]:
            articles_html += f"""
            <div class="article">
                <span class="source">{article.source}</span>
                <span class="relevance">★ {int(article.relevance_score)}</span>
                <div class="title"><a href="{article.link}">{article.title}</a></div>
                <div class="summary">{article.summary}</div>
                <div class="meta">{article.published[:16] if article.published else ''} • {article.category}</div>
            </div>
"""
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Daily Briefing - {datetime.now().strftime('%B %d, %Y')}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            padding: 20px;
        }}
        .container {{ max-width: 600px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: white;
            padding: 30px;
            border-radius: 16px 16px 0 0;
            text-align: center;
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        .header .date {{ opacity: 0.8; font-size: 14px; }}
        .location-badge {{
            background: rgba(255,255,255,0.2);
            padding: 6px 16px;
            border-radius: 20px;
            display: inline-block;
            margin-top: 12px;
            font-size: 13px;
        }}
        .interests {{ margin-top: 12px; }}
        .interests span {{
            background: rgba(255,107,53,0.3);
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 11px;
            margin: 0 3px;
        }}
        .section {{ background: white; padding: 24px; margin-bottom: 2px; }}
        .section h2 {{
            font-size: 18px;
            color: #333;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .article {{
            padding: 16px 0;
            border-bottom: 1px solid #eee;
        }}
        .article:last-child {{ border-bottom: none; }}
        .article .source {{
            font-size: 12px;
            color: #FF6B35;
            font-weight: 600;
            text-transform: uppercase;
        }}
        .article .title {{
            font-size: 16px;
            margin: 6px 0;
            line-height: 1.4;
        }}
        .article .title a {{
            color: #1a1a2e;
            text-decoration: none;
        }}
        .article .title a:hover {{ color: #FF6B35; }}
        .article .summary {{ font-size: 14px; color: #666; line-height: 1.5; }}
        .article .meta {{
            font-size: 12px;
            color: #999;
            margin-top: 8px;
        }}
        .relevance {{
            background: #10B981;
            color: white;
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 11px;
            float: right;
        }}
        .footer {{
            background: #1a1a2e;
            color: white;
            padding: 20px;
            border-radius: 0 0 16px 16px;
            text-align: center;
            font-size: 13px;
            opacity: 0.9;
        }}
        @media (max-width: 600px) {{
            body {{ padding: 10px; }}
            .header, .section, .footer {{ border-radius: 12px; margin-bottom: 10px; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📰 Good Morning, {profile.name}</h1>
            <div class="date">{datetime.now().strftime('%B %d, %Y')}</div>
            <div class="location-badge">📍 {profile.location}</div>
            <div class="interests">
                {" ".join([f'<span>{i}</span>' for i in profile.interests[:4]])}
            </div>
        </div>
        
        <div class="section">
            <h2>🔥 Top Stories for You</h2>
            {articles_html}
        </div>
        
        <div class="footer">
            <p>🤖 Powered by R2 • Your Personal AI News Curator</p>
        </div>
    </div>
</body>
</html>"""
        return html
    
    def run(self, user_id: str = "steven"):
        """Generate and deliver briefing for user"""
        print("=" * 50)
        print(f"📰 News Curator - {datetime.now().strftime('%B %d, %Y %H:%M')}")
        print("=" * 50)
        
        if user_id not in self.users:
            print(f"⚠️ User {user_id} not found")
            return
        
        profile = self.users[user_id]
        print(f"\n👤 User: {profile.name}")
        print(f"📍 Location: {profile.location}")
        print(f"🎯 Interests: {', '.join(profile.interests)}")
        
        # Fetch all articles
        print("\n📡 Fetching news from sources...")
        articles = self.fetcher.fetch_all()
        
        if not articles:
            print("⚠️ No articles fetched")
            return
        
        # Generate personalized HTML
        print("\n🎨 Generating personalized briefing...")
        html = self.generate_html(profile, articles)
        
        # Save HTML
        html_path = DATA_DIR / "briefing_latest.html"
        with open(html_path, 'w') as f:
            f.write(html)
        print(f"✓ HTML saved: {html_path}")
        
        # Deliver
        print(f"\n📤 Delivering via {profile.delivery_method}...")
        
        # Try iMessage first
        pdf_path = self.delivery.to_pdf(html, f"briefing_{user_id}")
        
        if profile.delivery_method in ["imessage", "both"]:
            msg = f"📰 Your daily briefing - {datetime.now().strftime('%B %d')}"
            self.delivery.send_imessage(profile.phone, msg, pdf_path)
        
        if profile.delivery_method in ["email", "both"]:
            self.delivery.send_email(
                profile.email, 
                f"Morning Briefing - {datetime.now().strftime('%B %d, %Y')}",
                html,
                pdf_path
            )
        
        print("\n✅ Briefing complete!")

def main():
    """Entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="News Curator")
    parser.add_argument("--user", "-u", default="steven", help="User ID")
    args = parser.parse_args()
    
    curator = NewsCurator()
    curator.run(args.user)

if __name__ == "__main__":
    main()
