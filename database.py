import duckdb
import pandas as pd
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)

DB_FILE = 'chicago_crimes.duckdb'

def get_connection():
    return duckdb.connect(DB_FILE)

def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS crimes (
            id VARCHAR PRIMARY KEY,
            case_number VARCHAR,
            date TIMESTAMP,
            block VARCHAR,
            iucr VARCHAR,
            primary_type VARCHAR,
            description VARCHAR,
            location_description VARCHAR,
            arrest BOOLEAN,
            domestic BOOLEAN,
            beat VARCHAR,
            district VARCHAR,
            ward VARCHAR,
            community_area VARCHAR,
            fbi_code VARCHAR,
            x_coordinate FLOAT,
            y_coordinate FLOAT,
            year INTEGER,
            updated_on TIMESTAMP,
            latitude FLOAT,
            longitude FLOAT
        )
    """)
    conn.close()

def insert_data(df: pd.DataFrame):
    if df.empty:
        return
    conn = get_connection()
    
    # Clean up column names and types to match schema
    cols = [
        "id", "case_number", "date", "block", "iucr", "primary_type", 
        "description", "location_description", "arrest", "domestic", 
        "beat", "district", "ward", "community_area", "fbi_code", 
        "x_coordinate", "y_coordinate", "year", "updated_on", 
        "latitude", "longitude"
    ]
    
    for c in cols:
        if c not in df.columns:
            df[c] = None
    
    df = df[cols] 

    df['date'] = pd.to_datetime(df['date'])
    df['updated_on'] = pd.to_datetime(df['updated_on'])
    
    try:
        conn.execute("INSERT OR IGNORE INTO crimes SELECT * FROM df")
    except Exception as e:
        logging.warning(f"INSERT OR IGNORE failed, falling back to NOT IN: {e}")
        conn.execute("""
            INSERT INTO crimes
            SELECT * FROM df 
            WHERE id NOT IN (SELECT id FROM crimes)
        """)
    conn.close()

def get_latest_updated_on() -> Optional[str]:
    conn = get_connection()
    res = conn.execute("SELECT MAX(updated_on) FROM crimes").fetchone()
    conn.close()
    if res and res[0]:
        return str(res[0]).replace(' ', 'T')
    return None

def check_and_load_years(years):
    if not years:
        return
    conn = get_connection()
    existing_years = conn.execute("SELECT DISTINCT year FROM crimes WHERE year IS NOT NULL").df()
    conn.close()
    
    existing = set([int(y) for y in existing_years['year'].tolist() if y])
    for y in years:
        if int(y) not in existing:
            # We must fetch!
            import data_pipeline # Internal import avoids circular deps
            data_pipeline.fetch_data_for_year(int(y))

def get_base_filter_query(years=None, months=None, dows=None, time_range=None, crimes=None):
    where = "1=1"
    if years:
        where += f" AND year IN ({','.join(map(str, years))})"
    if months:
        where += f" AND extract(month from date) IN ({','.join(map(str, months))})"
    if dows:
        where += f" AND (extract(isodow from date) - 1) IN ({','.join(map(str, dows))})" 
    if time_range and len(time_range) == 2:
        where += f" AND extract(hour from date) BETWEEN {int(time_range[0])} AND {int(time_range[1])}"
    if crimes:
        crime_strs = [f"'{c.replace(chr(39), chr(39)+chr(39))}'" for c in crimes]
        where += f" AND primary_type IN ({','.join(crime_strs)})"
    return where

def get_spatial_aggregations(spatial_agg, years=None, months=None, dows=None, time_range=None, crimes=None):
    conn = get_connection()
    where = get_base_filter_query(years, months, dows, time_range, crimes)
    
    # Fast database aggregations computing the top cluster colors on millions of items efficiently!
    query = f"""
    WITH filtered AS (
        SELECT {spatial_agg}, primary_type, latitude, longitude 
        FROM crimes 
        WHERE {spatial_agg} IS NOT NULL AND latitude IS NOT NULL AND longitude IS NOT NULL AND {where}
    ),
    counts AS (
        SELECT {spatial_agg}, COUNT(*) as total_crimes, AVG(latitude) as latitude, AVG(longitude) as longitude
        FROM filtered 
        GROUP BY {spatial_agg}
    ),
    ranks AS (
        SELECT {spatial_agg}, primary_type, COUNT(*) as c_count,
               ROW_NUMBER() OVER(PARTITION BY {spatial_agg} ORDER BY COUNT(*) DESC) as rn
        FROM filtered
        GROUP BY {spatial_agg}, primary_type
    )
    SELECT c.{spatial_agg}, c.total_crimes, c.latitude, c.longitude, r.primary_type
    FROM counts c
    JOIN ranks r ON c.{spatial_agg} = r.{spatial_agg}
    WHERE r.rn = 1
    """
    df = conn.execute(query).df()
    conn.close()
    return df

def get_temporal_aggregations(years=None, months=None, dows=None, time_range=None, crimes=None):
    conn = get_connection()
    where = get_base_filter_query(years, months, dows, time_range, crimes)
    
    query = f"""
    SELECT year, extract(hour from date) as hour, COUNT(*) as count
    FROM crimes
    WHERE date IS NOT NULL AND {where}
    GROUP BY year, hour
    ORDER BY year, hour
    """
    df = conn.execute(query).df()
    conn.close()
    return df

def fetch_data_for_dashboard(start_year=None) -> pd.DataFrame:
    conn = get_connection()
    query = "SELECT * FROM crimes"
    if start_year:
        query += f" WHERE year >= {start_year}"
    df = conn.execute(query).df()
    conn.close()
    return df
