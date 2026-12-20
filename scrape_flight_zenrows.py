import json
import os
import re
import requests
from dotenv import load_dotenv
from urllib.parse import urlencode

load_dotenv()
ZENROWS_API_KEY = os.environ["ZENROWS_API_KEY"]

DS1_PATTERN = re.compile(
    r"AF_initDataCallback\(\{key: 'ds:1'.*?data:(\[.*?\]), sideChannel: \{\}\}\);",
    re.S,
)


def build_search_url(origin, destination, depart, return_date=None,
                     hl="en", gl="us", curr="USD"):
    query = f"Flights to {destination} from {origin} on {depart}"
    query += f" through {return_date}" if return_date else " one way"
    params = {"q": query, "hl": hl, "gl": gl, "curr": curr}
    return "https://www.google.com/travel/flights?" + urlencode(params)


def fetch_page(url, proxy_country="us"):
    response = requests.get(
        "https://api.zenrows.com/v1/",
        params={
            "apikey": ZENROWS_API_KEY,
            "url": url,
            "mode": "auto",
            "proxy_country": proxy_country,
        },
        timeout=180,
    )
    response.raise_for_status()
    return response.text


def extract_ds1(html):
    match = DS1_PATTERN.search(html)
    return json.loads(match.group(1)) if match else None


def format_time(parts):
    if not parts:
        return "--:--"
    hour = parts[0] or 0
    minute = parts[1] if len(parts) > 1 and parts[1] else 0
    return f"{hour:02d}:{minute:02d}"


def parse_flights(data):
    flights = []
    for index in (2, 3):
        block = data[index] if len(data) > index else None
        if not isinstance(block, list) or not block or not isinstance(block[0], list):
            continue
        for item in block[0]:
            try:
                info, legs = item[0], item[0][2]
                flights.append({
                    "airline": info[1][0] if info[1] else "Unknown",
                    "stops": len(legs) - 1,
                    "origin": legs[0][3],
                    "destination": legs[-1][6],
                    "departs": format_time(legs[0][8]),
                    "arrives": format_time(legs[-1][10]),
                    "duration_min": info[9],
                    "price": item[1][0][-1],
                })
            except (IndexError, TypeError):
                continue
    return flights


def is_empty_or_blocked(html, data, flights):
    if "/travel/flights/unsupported" in html:
        return "unsupported_redirect"
    if "consent.google.com" in html or "Before you continue to Google" in html:
        return "consent_page"
    if data is None:
        return "no_data_block"
    if not flights:
        return "empty_result"
    return None


if __name__ == "__main__":
    url = build_search_url("JFK", "LHR", "2027-01-31", "2027-02-17")
    html = fetch_page(url, proxy_country="us")
    data = extract_ds1(html)
    flights = parse_flights(data) if data else []

    problem = is_empty_or_blocked(html, data, flights)
    if problem:
        raise SystemExit(f"Run failed: {problem}. Nothing saved.")

    print(f"{len(flights)} itineraries found\n")
    for flight in sorted(flights, key=lambda f: f["price"])[:5]:
        stops = "Nonstop" if flight["stops"] == 0 else f"{flight['stops']} stop" + ("s" if flight["stops"] > 1 else "")
        hours, minutes = divmod(flight["duration_min"], 60)
        print(f"{flight['airline']:<18} {stops:<10} "
              f"{flight['origin']} {flight['departs']} -> "
              f"{flight['destination']} {flight['arrives']}  "
              f"{hours}h {minutes:02d}m  ${flight['price']}")