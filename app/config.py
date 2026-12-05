
from pathlib import Path

# Project base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Project directories
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
LOG_DIR = BASE_DIR / "logs"

# SQLite database location
DB_PATH = DATA_DIR / "regulatory.db"

# RBI and SEBI RSS feed URLs
RSS_FEEDS = {
    "RBI": "https://rbi.org.in/notifications_rss.xml",
    "SEBI": "https://www.sebi.gov.in/sebirss.xml"
}

# RSS polling interval
POLL_INTERVAL_MINUTES = 30

# User agent
USER_AGENT = (
    "RegulatoryRAGAssistant/1.0 "
    "(research and regulatory monitoring)"
)

# Create required directories automatically
for directory in [DATA_DIR, RAW_DIR, LOG_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

print("Project configuration loaded successfully.")
