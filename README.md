# Google Flights Scraper in Python with Zenrows

Google has had no public flights API since QPX Express shut down on 10 April 2018. This repo fetches public Google Flights results pages with [Zenrows Fetch](https://www.zenrows.com/products/fetch), reads the fares from the page's embedded `ds:1` data block, and checks every run for silent failures before saving anything.

It's the companion code for the Zenrows article [No Google Flights API? How to Scrape Google Flights With Python](ARTICLE_LINK).

Last tested: 20 December 2026.

## What's in this repo

| File | What it does |
|---|---|
| `scrape_flight_zenrows.py` | Builds a Google Flights search URL, fetches it with Zenrows Fetch, parses the fares from `ds:1`, and prints the five cheapest |
| `daily_prices.py` | Runs a list of routes, saves every itinerary to SQLite, logs failed runs, and prints an alert when a fare drops below your threshold |
| `scrape_flight_batch.py` | Sends the same route list to Zenrows Batch as one job and parses the results |
| `.github/workflows/daily-prices.yml` | Runs `daily_prices.py` every day at 06:00 UTC and commits the updated database |
| `prices.db` | The SQLite database of collected fares |
| `.env.example` | Template for your API key |

## Requirements

- Python 3.10 or above
- A Zenrows API key. [Sign up](https://app.zenrows.com/register) to get one. The free plan includes 5,000 credits a month.
- Node.js, only if you want to use the Zenrows MCP server or CLI

## Setup

Clone the repo and create a virtual environment:

```bash
git clone https://github.com/Bennykillua/google-flights-scraper-python.git
cd google-flights-scraper-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy the example file and add your key:

```bash
cp .env.example .env
```

```
ZENROWS_API_KEY=your_api_key
```

Don't put spaces around the `=`.

## Usage

### Search one route

```bash
python scrape_flight_zenrows.py
```

```
20 itineraries found

Tap Air Portugal   1 stop     JFK 22:00 -> LHR 17:30  14h 30m  $608
ITA                1 stop     JFK 21:05 -> LHR 09:40  31h 35m  $807
American           Nonstop    JFK 18:25 -> LHR 06:20  6h 55m  $827
American           Nonstop    JFK 10:10 -> LHR 22:10  7h 00m  $827
American           Nonstop    JFK 21:00 -> LHR 09:15  7h 15m  $827
```

Prices are round-trip totals for one adult, in the currency set by `curr` in the search URL. To change the route or dates, edit the `build_search_url()` call at the bottom of the script.

### Collect fares for several routes

```bash
python daily_prices.py
```

```
JFK-LHR: 20 itineraries, cheapest $608 on Tap Air Portugal
LAX-NRT: 6 itineraries, cheapest $697 on ZIPAIR Tokyo
ORD-CDG: 7 itineraries, cheapest $801 on Icelandair
```

Edit `ROUTES` to set your routes and `alert_below` thresholds. The script searches trips leaving 30 days from today, for 7 days. Change `DAYS_AHEAD` and `TRIP_LENGTH` to adjust.

The database has two tables:

- `fares`: every itinerary from every successful run
- `runs`: one row per route per run, with its status (`ok`, `unsupported_redirect`, `consent_page`, `no_data_block`, `empty_result` or `fetch_error`) and itinerary count

### Use Batch for a longer route list

```bash
python scrape_flight_batch.py
```

```
Submitted job JOB_ID with 3 routes
Job completed
LAX-NRT: 6 itineraries, cheapest $734
ORD-CDG: 8 itineraries, cheapest $706
JFK-LHR: 20 itineraries, cheapest $608
```

Results come back in no fixed order. Each task carries its route as `external_id`.

## Run it daily with GitHub Actions

1. Fork or push this repo to your GitHub account.
2. Add your key under **Settings → Secrets and variables → Actions** as a repository secret named `ZENROWS_API_KEY`.
3. Under **Settings → Actions → General → Workflow permissions**, choose **Read and write permissions**, so the workflow can commit `prices.db`.
4. Test it from the **Actions** tab with **Run workflow**, or:

```bash
gh workflow run daily-prices.yml
gh run watch
```

## Use it from an AI agent

Load your key, then add the Zenrows MCP server to Claude Code:

```bash
export ZENROWS_API_KEY=$(python -c "from dotenv import dotenv_values; print(dotenv_values('.env')['ZENROWS_API_KEY'])")
claude mcp add zenrows -e ZENROWS_API_KEY=$ZENROWS_API_KEY -- npx -y @zenrows/mcp
```

In your prompt, ask the agent to use the Zenrows MCP fetch tool, not the scripts in this folder.

## Troubleshooting

| Status or error | What it means | What to do |
|---|---|---|
| `empty_result` | The page loaded but no fares were parsed | Save the HTML and search it for `ds:1`. If the block is there, the parser needs updating |
| `no_data_block` | The page had no `ds:1` block | Wait a few seconds and run it again |
| `unsupported_redirect` | Google redirected the search to `/travel/flights/unsupported` | Check the search URL in a browser |
| `consent_page` | Google showed its consent page | Set `proxy_country` to match `gl` and `curr`, for example `us` with `USD` |
| `AUTH002 Invalid API key` (MCP) | The key reached the MCP server empty | Activate `.venv`, check `echo $ZENROWS_API_KEY`, then remove and re-add the server |

The positions `parse_flights()` reads from `ds:1` come from inspecting the page on 20 December 2026. Google doesn't document them, so they can change.

## Legal

This code only fetches public search results pages. It doesn't book, log in or collect personal data. Read [Google's Terms of Service](https://policies.google.com/terms) before you run it. This isn't legal advice.

## License

See [LICENSE](LICENSE).

## Related article

This repository accompanies the Zenrows article:

[No Google Flights API? How to Scrape Google Flights With Python](https://www.zenrows.com/blog/no-google-flights-api-how-to-scrape-google-flights-with-python)