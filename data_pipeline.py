import requests
import pandas as pd
import time
from database import init_db, insert_data, get_latest_updated_on
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)

API_URL = "https://data.cityofchicago.org/resource/ijzp-q8t2.json"
LIMIT = 50000

def fetch_data(start_year=2024, incremental=True):
    init_db()
    
    query_params = {
        "$limit": LIMIT,
        "$where": f"year >= {start_year}",
        "$order": "updated_on ASC"
    }

    if incremental:
        latest = get_latest_updated_on()
        if latest:
            formatted_latest = latest.replace(" ", "T")
            query_params["$where"] += f" AND updated_on > '{formatted_latest}'"

    offset = 0
    total_inserted = 0

    while True:
        query_params["$offset"] = offset
        logging.info(f"Fetching from offset {offset} with limit {LIMIT} and where {query_params['$where']}...")
        
        response = requests.get(API_URL, params=query_params)
        
        if response.status_code == 200:
            data = response.json()
            if not data:
                logging.info("No more data to fetch.")
                break
            
            df = pd.DataFrame(data)
            if df.empty:
                break
                
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], format='mixed', errors='coerce')
            if 'updated_on' in df.columns:
                df['updated_on'] = pd.to_datetime(df['updated_on'], format='mixed', errors='coerce')
            
            for col in ['latitude', 'longitude', 'x_coordinate', 'y_coordinate', 'year']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            for col in ['arrest', 'domestic']:
                if col in df.columns:
                    df[col] = df[col].astype(str).str.lower() == 'true'
            
            insert_data(df)
            total_inserted += len(df)
            logging.info(f"Inserted {len(df)} records. Session Total: {total_inserted}")
            
            if len(data) < LIMIT:
                break
            offset += LIMIT
            time.sleep(0.5)
        else:
            logging.error(f"Failed to fetch data: {response.text}")
            break

def fetch_data_for_year(year):
    init_db()
    
    query_params = {
        "$limit": LIMIT,
        "$where": f"year = {year}",
        "$order": "updated_on ASC"
    }

    offset = 0
    total_inserted = 0
    logging.info(f"On-demand fetching triggered for explicit year: {year}")

    while True:
        query_params["$offset"] = offset
        response = requests.get(API_URL, params=query_params)
        
        if response.status_code == 200:
            data = response.json()
            if not data:
                break
            
            df = pd.DataFrame(data)
            if df.empty:
                break
                
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], format='mixed', errors='coerce')
            if 'updated_on' in df.columns:
                df['updated_on'] = pd.to_datetime(df['updated_on'], format='mixed', errors='coerce')
            
            for col in ['latitude', 'longitude', 'x_coordinate', 'y_coordinate', 'year']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')

            for col in ['arrest', 'domestic']:
                if col in df.columns:
                    df[col] = df[col].astype(str).str.lower() == 'true'
            
            insert_data(df)
            total_inserted += len(df)
            
            if len(data) < LIMIT:
                break
            offset += LIMIT
            time.sleep(0.5) 
        else:
            logging.error(f"Failed to fetch data for year {year}: {response.text}")
            break
            
    logging.info(f"Finished caching year {year}. Downloaded {total_inserted} records.")


def start_background_job():
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        scheduler = BackgroundScheduler()
        # Ensure fresh data continuously patches into our cache
        scheduler.add_job(lambda: fetch_data(start_year=2024, incremental=True), 'interval', minutes=10)
        scheduler.start()
        logging.info("Background data fetching job started. Next incremental load scheduled.")
    except Exception as e:
        logging.error(f"Failed to start scheduler: {e}")

if __name__ == "__main__":
    logging.info("Starting initial data load...")
    fetch_data(start_year=2024, incremental=True)
    logging.info("Initial load complete.")
