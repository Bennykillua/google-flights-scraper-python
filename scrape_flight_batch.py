import os
import time

import requests
from dotenv import load_dotenv

from scrape_flight_zenrows import build_search_url, extract_ds1, parse_flights

load_dotenv()

BATCH_URL = "https://async.api.zenrows.com/v1"
HEADERS = {"X-API-Key": os.environ["ZENROWS_API_KEY"]}

routes = [("JFK", "LHR"), ("LAX", "NRT"), ("ORD", "CDG")]
tasks = [
    {"url": build_search_url(o, d, "2027-01-31", "2027-02-17"), "external_id": f"{o}-{d}"}
    for o, d in routes
]

job = requests.post(f"{BATCH_URL}/jobs", headers=HEADERS, timeout=60, json={
    "type": "regular",
    "status": "closed",
    "zenrows_params": {"mode": "auto", "proxy_country": "us"},
    "tasks": tasks,
}).json()
job_id = job["job_id"]
print(f"Submitted job {job_id} with {len(tasks)} routes")

while True:
    run = requests.get(f"{BATCH_URL}/jobs/{job_id}", headers=HEADERS, timeout=60).json()
    status = run["latest_run"]["status"]
    if status in ("completed", "failed", "stopped"):
        print(f"Job {status}")
        break
    time.sleep(30)

rows, cursor = [], None
while True:
    params = {"status": "successful"}
    if cursor:
        params["cursor"] = cursor
    page = requests.get(f"{BATCH_URL}/jobs/{job_id}/results", headers=HEADERS,
                        params=params, timeout=60).json()
    rows.extend(page["results"])
    cursor = page.get("next_cursor")
    if not cursor:
        break

for row in rows:
    html = requests.get(f"{BATCH_URL}/jobs/{job_id}/tasks/{row['task_id']}/content",
                        headers=HEADERS, timeout=60).text
    data = extract_ds1(html)
    flights = parse_flights(data) if data else []
    cheapest = min((f["price"] for f in flights), default=None)
    print(f"{row['external_id']}: {len(flights)} itineraries, cheapest ${cheapest}")