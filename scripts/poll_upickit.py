#!/usr/bin/env python3
import sys
import requests

if __name__ == '__main__':
    try:
        r = requests.post('http://localhost:5002/api/internal/poll-upickit', timeout=60)
        r.raise_for_status()
        data = r.json()
        print(f"Poll complete. New cars: {data['new_cars']}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
