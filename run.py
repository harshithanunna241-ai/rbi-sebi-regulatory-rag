
from app.ingestion.database import initialize_database
from app.ingestion.scheduler import start_scheduler


def main():

    print("=" * 60)
    print("REGULATORY RAG ASSISTANT")
    print("RBI + SEBI Regulatory Monitoring System")
    print("=" * 60)

    # Initialize SQLite database
    initialize_database()

    # Start automatic RSS monitoring
    start_scheduler()


if __name__ == "__main__":
    main()
