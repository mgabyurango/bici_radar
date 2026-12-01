"""Store GBFS station snapshots in PostgreSQL."""
import os
from datetime import datetime, timezone
import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS stations (
  station_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  lat DOUBLE PRECISION NOT NULL,
  lon DOUBLE PRECISION NOT NULL,
  capacity INTEGER
);
CREATE TABLE IF NOT EXISTS snapshots (
  station_id TEXT REFERENCES stations(station_id),
  source_updated_at TIMESTAMPTZ NOT NULL,
  observed_at TIMESTAMPTZ NOT NULL,
  bikes_available INTEGER NOT NULL,
  docks_available INTEGER,
  is_renting BOOLEAN,
  PRIMARY KEY(station_id, source_updated_at)
);
CREATE INDEX IF NOT EXISTS snapshots_history_idx ON snapshots(station_id, observed_at DESC);
"""

def connection():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is required for persistent storage")
    return psycopg.connect(url)

def record(information, statuses, feed):
    from .gbfs import available
    observed = datetime.now(timezone.utc)
    mapping = {str(s["station_id"]): s for s in information}
    updated = feed.get("last_updated")
    if isinstance(updated, (float, int)):
        feed_time = datetime.fromtimestamp(updated, timezone.utc)
    elif isinstance(updated, str):
        feed_time = datetime.fromisoformat(updated.replace("Z", "+00:00"))
    else:
        feed_time = observed
    with connection() as conn:
        conn.execute(SCHEMA)
        for station_id, s in mapping.items():
            if s.get("lat") is None or s.get("lon") is None:
                continue
            conn.execute("""INSERT INTO stations(station_id,name,lat,lon,capacity)
              VALUES (%s,%s,%s,%s,%s) ON CONFLICT(station_id) DO UPDATE SET
              name=excluded.name,lat=excluded.lat,lon=excluded.lon,capacity=excluded.capacity""",
              (station_id, str(s.get("name") or station_id), s["lat"], s["lon"], s.get("capacity")))
        written = 0
        for s in statuses:
            sid = str(s.get("station_id"))
            if sid not in mapping or mapping[sid].get("lat") is None or mapping[sid].get("lon") is None:
                continue
            reported = s.get("last_reported")
            if isinstance(reported, (float, int)) and reported > 0:
                source_time = datetime.fromtimestamp(reported, timezone.utc)
            elif isinstance(reported, str):
                source_time = datetime.fromisoformat(reported.replace("Z", "+00:00"))
            else:
                source_time = feed_time
            result = conn.execute("""INSERT INTO snapshots
              (station_id,source_updated_at,observed_at,bikes_available,docks_available,is_renting)
              VALUES (%s,%s,%s,%s,%s,%s)
              ON CONFLICT(station_id,source_updated_at) DO NOTHING RETURNING station_id""",
              (sid, source_time, observed, available(s), s.get("num_docks_available"), bool(s.get("is_renting", True))))
            written += result.fetchone() is not None
    return written
