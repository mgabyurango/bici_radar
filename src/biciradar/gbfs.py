"""GBFS client. The discovery URL can be overridden if the provider changes it."""
import os
import requests

DISCOVERY = "https://bogota.publicbikesystem.net/customer/gbfs/v3.0/gbfs.json"
FALLBACK = "https://bogota.publicbikesystem.net/customer/gbfs/v2/en/"

def read(url):
    response = requests.get(url, timeout=20, headers={"User-Agent": "BiciRadar/0.1 research"})
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or "data" not in data:
        raise ValueError("Unexpected GBFS payload")
    return data

def endpoints():
    try:
        data = read(os.getenv("GBFS_DISCOVERY_URL", DISCOVERY))["data"]
        if "feeds" in data:
            feeds = data["feeds"]
        else:
            lang = "en" if "en" in data else "es"
            feeds = data[lang]["feeds"]
        mapping = {f["name"]: f["url"] for f in feeds}
        if "station_information" in mapping and "station_status" in mapping:
            return mapping
    except (requests.RequestException, KeyError, ValueError, TypeError):
        pass
    return {name: FALLBACK + name + ".json" for name in ("station_information", "station_status")}

def fetch():
    urls = endpoints()
    info = read(urls["station_information"])
    status = read(urls["station_status"])
    return info["data"]["stations"], status["data"]["stations"], status

def available(row):
    if row.get("num_bikes_available") is not None:
        return max(0, int(row["num_bikes_available"]))
    return max(0, sum(int(v.get("count", 0)) for v in row.get("vehicle_types_available", [])))
