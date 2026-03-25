#!/usr/bin/env python3
"""
Web Scraper for Freight Rates
=============================
Primary: BeautifulSoup scraping of public freight data.
Fallback 1: FRED API for supply chain indices.
Fallback 2: Bundled static CSV dataset.

Uses Python logging module (no print statements).
"""

import os
import csv
import math
import random
import logging
from datetime import datetime, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ─── Logging Configuration ───────────────────────────────────────────────────
LOG_DIR = Path(__file__).parent.parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('scraper')

# ─── Configuration ───────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent.parent / 'data'
RAW_DIR = DATA_DIR / 'raw'
PROCESSED_DIR = DATA_DIR / 'processed'

FRED_API_KEY = os.environ.get('FRED_API_KEY', '')
FRED_SERIES_IDS = [
    'PCUATWATWAT',   # Producer Price Index: Deep Sea Freight Transportation
    'PCU4841114841110',  # Trucking (general freight, long-distance)
]

# ─── Strategy 1: Web Scraping ────────────────────────────────────────────────

def scrape_freight_rates():
    """
    Attempt to scrape freight rate data from public logistics sources.
    Returns list of dicts or None if scraping fails.
    """
    logger.info("Strategy 1: Attempting web scraping...")
    urls = [
        'https://www.freightos.com/freight-resources/freight-rate-blog/',
        'https://www.xeneta.com/blog',
    ]

    rates = []
    for url in urls:
        try:
            logger.info(f"  Requesting: {url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                              'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Look for rate-related data in tables or structured elements
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows[1:]:  # Skip header
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 3:
                        rates.append({
                            'source': url,
                            'data': [cell.get_text(strip=True) for cell in cells],
                            'scraped_at': datetime.now().isoformat()
                        })

            logger.info(f"  Found {len(rates)} data points from {url}")

        except requests.RequestException as e:
            logger.warning(f"  Scraping failed for {url}: {e}")
            continue

    if rates:
        logger.info(f"  ✅ Scraping successful: {len(rates)} total records")
        return rates

    logger.warning("  ❌ Web scraping yielded no data — falling back")
    return None


# ─── Strategy 2: FRED API ────────────────────────────────────────────────────

def fetch_fred_data():
    """
    Fetch supply chain economic indicators from FRED API.
    Requires FRED_API_KEY environment variable.
    """
    logger.info("Strategy 2: Attempting FRED API...")

    if not FRED_API_KEY:
        logger.warning("  ❌ FRED_API_KEY not set — skipping FRED API")
        return None

    records = []
    for series_id in FRED_SERIES_IDS:
        try:
            url = (
                f"https://api.stlouisfed.org/fred/series/observations"
                f"?series_id={series_id}"
                f"&api_key={FRED_API_KEY}"
                f"&file_type=json"
                f"&sort_order=desc"
                f"&limit=90"
            )
            logger.info(f"  Fetching FRED series: {series_id}")
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            data = response.json()

            for obs in data.get('observations', []):
                if obs['value'] != '.':
                    records.append({
                        'date': obs['date'],
                        'series': series_id,
                        'value': float(obs['value']),
                        'source': 'fred_api'
                    })

            logger.info(f"  Retrieved {len(data.get('observations', []))} observations")

        except Exception as e:
            logger.warning(f"  FRED API error for {series_id}: {e}")
            continue

    if records:
        logger.info(f"  ✅ FRED API successful: {len(records)} observations")
        return records

    logger.warning("  ❌ FRED API yielded no data — falling back")
    return None


# ─── Strategy 3: Static CSV Fallback ─────────────────────────────────────────

def generate_static_dataset():
    """
    Generate a realistic static freight rate dataset as fallback.
    Uses deterministic seed for reproducibility.
    """
    logger.info("Strategy 3: Generating static fallback dataset...")
    random.seed(42)

    base_date = datetime.now() - timedelta(days=90)
    routes = [
        ('Shanghai, CN', 'Los Angeles, CA', 2.50, 1.50, ['Maersk', 'COSCO', 'Evergreen']),
        ('Shanghai, CN', 'Newark, NJ',      3.00, 1.80, ['MSC', 'Hapag-Lloyd', 'ONE']),
        ('Shenzhen, CN', 'Long Beach, CA',   2.40, 1.40, ['Yang Ming', 'ZIM', 'HMM']),
        ('Rotterdam, NL', 'Newark, NJ',      1.80, 1.20, ['CMA CGM', 'Maersk', 'MSC']),
    ]

    records = []
    for day in range(91):
        d = base_date + timedelta(days=day)
        date_str = d.strftime('%Y-%m-%d')
        doy = d.timetuple().tm_yday

        for origin, dest, base_rate, volatility, carriers in routes:
            # Realistic rate with seasonal variation + noise
            seasonal = math.sin(doy * 0.06) * 0.40
            trend = day * 0.003  # Slight upward trend
            noise = random.gauss(0, 0.15)
            rate = round(max(0.50, base_rate + random.uniform(0, volatility) + seasonal + trend + noise), 4)
            fuel = round(0.15 + random.uniform(0, 0.12), 4)

            records.append({
                'rate_date': date_str,
                'origin': origin,
                'destination': dest,
                'carrier': random.choice(carriers),
                'rate_per_kg': rate,
                'fuel_surcharge': fuel,
                'total_rate': round(rate + fuel, 4),
                'currency': 'USD',
                'source': 'static_fallback'
            })

    logger.info(f"  ✅ Generated {len(records)} freight rate records (4 routes × 91 days)")
    return records


# ─── Output ──────────────────────────────────────────────────────────────────

def save_to_csv(records, filename='freight_rates.csv'):
    """Save records to CSV in data/raw/ directory."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    filepath = RAW_DIR / filename

    if not records:
        logger.error("No records to save!")
        return None

    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    logger.info(f"💾 Saved {len(records)} records to {filepath}")
    return filepath


# ─── Main Pipeline ───────────────────────────────────────────────────────────

def run_scraper():
    """
    Execute the three-tier data ingestion strategy.
    Returns filepath to the saved CSV.
    """
    logger.info("=" * 60)
    logger.info("FREIGHT RATE DATA INGESTION PIPELINE")
    logger.info("=" * 60)

    # Strategy 1: Web scraping
    data = scrape_freight_rates()
    if data:
        return save_to_csv(data, 'freight_rates_scraped.csv')

    # Strategy 2: FRED API
    fred_data = fetch_fred_data()
    if fred_data:
        return save_to_csv(fred_data, 'freight_rates_fred.csv')

    # Strategy 3: Static fallback (always works)
    static_data = generate_static_dataset()
    filepath = save_to_csv(static_data, 'freight_rates.csv')

    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info("=" * 60)
    return filepath


if __name__ == '__main__':
    run_scraper()
