import requests
import pandas as pd
import logging

logging.basicConfig(level=logging.INFO)

API_URL = "https://data.cityofchicago.org/resource/ijzp-q8t2.json"

def ping_socrata(query_string: str) -> pd.DataFrame:
    """Executes a raw SoQL string against the Chicago Socrata API"""
    try:
        logging.info(f"SoQL Query: {query_string.strip()}")
        # Prevent oversized requests
        if "LIMIT" not in query_string.upper():
            query_string += " LIMIT 50000"
            
        response = requests.get(API_URL, params={"$query": query_string})
        if response.status_code == 200:
            data = response.json()
            if not data:
                return pd.DataFrame()
                
            df = pd.DataFrame(data)
            
            # Cast generic numeric values seamlessly
            for col in ['latitude', 'longitude', 'avg_lat', 'avg_lon', 'total_crimes', 'count', 'c_count', 'year', 'hour']:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            return df
        else:
            logging.error(f"Socrata Error ({response.status_code}): {response.text}")
            return pd.DataFrame()
    except Exception as e:
        logging.error(f"Network exception calling Socrata API: {e}")
        return pd.DataFrame()

def get_base_filter_soql(years=None, months=None, dows=None, time_blocks=None, crimes=None) -> str:
    """Translates Dash UI states into native SoQL conditional logic"""
    conditions = ["latitude IS NOT NULL"]
    
    if years:
        ys = ','.join(map(str, years))
        conditions.append(f"year in ({ys})")
        
    if months:
        ms = ','.join(map(str, months))
        conditions.append(f"date_extract_m(date) in ({ms})")
        
    if dows:
        # Convert UI (Mon=0, Sun=6) into Socrata date_extract_dow (Sun=0, Sat=6)
        socrata_dows = []
        for d in dows:
            s_val = (d + 1) % 7
            socrata_dows.append(str(s_val))
        ds = ','.join(socrata_dows)
        conditions.append(f"date_extract_dow(date) in ({ds})")
        
    if time_blocks:
        hour_list = []
        mapping = {
            'Midnight': [0,1,2,3,4],
            'Morning': [5,6,7,8,9,10,11],
            'Afternoon': [12,13,14,15,16],
            'Evening': [17,18,19,20],
            'Night': [21,22,23]
        }
        for tb in time_blocks:
            if tb in mapping:
                hour_list.extend(mapping[tb])
        if hour_list:
            hs = ','.join(map(str, hour_list))
            conditions.append(f"date_extract_hh(date) in ({hs})")
        
    if crimes:
        crime_strs = [f"'{c.replace(chr(39), chr(39)+chr(39))}'" for c in crimes]
        conditions.append(f"primary_type in ({','.join(crime_strs)})")
        
    return " AND ".join(conditions)

def get_spatial_aggregations(spatial_agg, years=None, months=None, dows=None, time_blocks=None, crimes=None):
    where = get_base_filter_soql(years, months, dows, time_blocks, crimes)
    
    # We query Top 50,000 spatial intersections.
    query = f"""
    SELECT {spatial_agg}, primary_type, count(id) as c_count, avg(latitude) as avg_lat, avg(longitude) as avg_lon
    WHERE {where} AND {spatial_agg} IS NOT NULL
    GROUP BY {spatial_agg}, primary_type
    ORDER BY c_count DESC
    LIMIT 50000
    """
    df = ping_socrata(query)
    
    if df.empty:
        return df

    counts = df.groupby(spatial_agg)['c_count'].sum().reset_index(name='total_crimes')
    df_sorted = df.sort_values([spatial_agg, 'c_count'], ascending=[True, False]).drop_duplicates(subset=[spatial_agg])
    final_df = pd.merge(counts, df_sorted[[spatial_agg, 'primary_type', 'avg_lat', 'avg_lon']], on=spatial_agg)
    return final_df

def get_temporal_aggregations(years=None, months=None, dows=None, time_blocks=None, crimes=None):
    where = get_base_filter_soql(years, months, dows, time_blocks, crimes)
    
    query = f"""
    SELECT year, date_extract_hh(date) as hour, count(id) as count
    WHERE {where} AND year IS NOT NULL
    GROUP BY year, hour
    ORDER BY year, hour
    LIMIT 50000
    """
    return ping_socrata(query)

def fetch_unique_values(column_name: str) -> list:
    query = f"SELECT DISTINCT {column_name} WHERE {column_name} IS NOT NULL LIMIT 50000"
    df = ping_socrata(query)
    if not df.empty and column_name in df.columns:
        return sorted([str(x) for x in df[column_name].tolist() if x])
    return []
