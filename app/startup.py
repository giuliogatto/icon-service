"""Startup script - download and index icons."""
from app.downloader import download_icons
from app.indexer import index_all_icons


def main():
    """Run startup tasks."""
    print("=== Running startup tasks ===")
    
    # Download icons if not present
    download_icons()
    
    # Index icons if database is empty
    index_all_icons()
    
    print("=== Startup tasks complete ===")


if __name__ == "__main__":
    main()
