import sqlite3
from datetime import date, datetime, timedelta, timezone

import requests

from scrape_flight_zenrows import (
    build_search_url, fetch_page, extract_ds1, parse_flights, is_empty_or_blocked,
)


ROUTES = [
    {"origin": "JFK", "destination": "LHR", "alert_below": 580},
    {"origin": "LAX", "destination": "NRT", "alert_below": 650},
    {"origin": "ORD", "destination": "CDG", "alert_below": 750},
]
DAYS_AHEAD = 30
TRIP_LENGTH = 7


def setup_db(path="prices.db"):
    conn = sqlite3.connect(path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS fares (
            scraped_at TEXT, origin TEXT, destination TEXT,
            depart_date TEXT, return_date TEXT, airline TEXT, stops INTEGER,
            departs TEXT, arrives TEXT, duration_min INTEGER, price INTEGER
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            scraped_at TEXT, origin TEXT, destination TEXT,
            status TEXT, itineraries INTEGER
        )""")
    return conn


def run():
    conn = setup_db()
    scraped_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    depart = date.today() + timedelta(days=DAYS_AHEAD)
    return_date = depart + timedelta(days=TRIP_LENGTH)

    for route in ROUTES:
        origin, destination = route["origin"], route["destination"]
        url = build_search_url(origin, destination, depart.isoformat(), return_date.isoformat())

        try:
            html = fetch_page(url)
        except requests.RequestException:
            html = ""
        data = extract_ds1(html) if html else None
        flights = parse_flights(data) if data else []
        problem = "fetch_error" if not html else is_empty_or_blocked(html, data, flights)

        conn.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?)",
                     (scraped_at, origin, destination, problem or "ok", len(flights)))
        if problem:
            print(f"{origin}-{destination}: skipped ({problem})")
            continue

        conn.executemany(
            "INSERT INTO fares VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(scraped_at, origin, destination, depart.isoformat(), return_date.isoformat(),
              f["airline"], f["stops"], f["departs"], f["arrives"],
              f["duration_min"], f["price"]) for f in flights],
        )
        cheapest = min(flights, key=lambda f: f["price"])
        print(f"{origin}-{destination}: {len(flights)} itineraries, "
              f"cheapest ${cheapest['price']} on {cheapest['airline']}")
        if cheapest["price"] < route["alert_below"]:
            print(f"ALERT: {origin}-{destination} is ${cheapest['price']}, "
                  f"below your ${route['alert_below']} threshold")

    conn.commit()
    conn.close()


if __name__ == "__main__":
    run()