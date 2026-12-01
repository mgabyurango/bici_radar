"""Poll the GBFS station status feed continuously."""
import logging
import os
import time
from .gbfs import fetch
from .database import record

logging.basicConfig(level=logging.INFO)

def main():
    seconds = max(60, int(os.getenv("POLL_SECONDS", "60")))
    while True:
        start = time.monotonic()
        try:
            info, statuses, meta = fetch()
            count = record(info, statuses, meta)
            logging.info("Stations=%d, new snapshots=%d, feed_ttl=%s", len(info), count, meta.get("ttl"))
        except Exception:
            logging.exception("GBFS collection failed; will retry")
        time.sleep(max(1, seconds - (time.monotonic() - start)))

if __name__ == "__main__":
    main()
