#!/usr/bin/env python3
import sys
import requests

if __name__ == '__main__':
    try:
        r = requests.post('http://localhost:5002/api/internal/scrape-ebay', timeout=300)
        r.raise_for_status()
        data = r.json()
        print(f"Scrape complete. Parts updated: {data['parts_updated']}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
