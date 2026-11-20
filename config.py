"""
Central configuration for ndtp-claim-monitoring.
Edit these lists to add or remove sources without touching collector code.
"""

from pathlib import Path

from dotenv import load_dotenv

# Load API keys from a local .env file (see .env.example). Safe to call even
# if the file doesn't exist -- sources that need keys will raise a clear error.
load_dotenv()

# Paths are anchored to the repo root, so scripts work from any directory.
ROOT_DIR = Path(__file__).resolve().parent
DB_PATH = str(ROOT_DIR / "data" / "claims.db")

# --- News RSS feeds (English) ----------------------------------------------
NEWS_FEEDS = [
    "http://feeds.bbci.co.uk/news/rss.xml",
    "https://www.theguardian.com/world/rss",
    "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
]

# --- News RSS feeds (Indonesian coverage) -----------------------------------
# Bahasa Indonesia feeds (ANTARA, Indonesia's national news agency).
INDONESIAN_NEWS_FEEDS = [
    "https://www.antaranews.com/rss/terkini.xml",
    "https://www.antaranews.com/rss/politik.xml",
]

# Indonesian coverage already published in English (no translation needed).
INDONESIAN_NEWS_FEEDS_EN = [
    "https://en.antaranews.com/rss/news.xml",
    "https://rss.thejakartapost.com/home",
]
# More Indonesian outlets (Kompas, Detik, Tempo...) publish RSS too, but URLs
# change often. See https://github.com/renomureza/feedid for a maintained list.

# --- Telegram (public channels, read via t.me/s/<channel>) ------------------
# Only add channels you have actually opened in a browser and verified.
# NOTE: kompascomupdate is a fan-run rebroadcast of Kompas.com, NOT an
# official Kompas channel (its own bio says so). Cite it accurately.
TELEGRAM_CHANNELS = [
    "kompascomupdate",
]

# --- Reddit -----------------------------------------------------------------
SUBREDDITS = [
    "news",
    "worldnews",
    "politics",
    "conspiracy",  # unverified claims cluster here, useful for testing
]
INDONESIAN_SUBREDDITS = [
    "indonesia",
    "indonesian",
]
REDDIT_POST_LIMIT = 50  # posts pulled per subreddit per run
