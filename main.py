import requests
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
import time

DB_URL = "postgresql://postgres:postgres@localhost:5432/rgbrands"
engine = create_engine(DB_URL)

def extract(pages=10):
    url = "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL"
    all_data = []

    print(f" {pages} number of pages")
    for p in range(1, pages+1):
        try:
            params = {'format': 'json', 'page': p}
            resp_raw = requests.get(url, params=params, timeout=10)
            resp_raw.raise_for_status()

            resp = resp_raw.json()

            if len(resp) < 2 or resp[1] is None:
                print(f"Page {p} has no data")
                continue

            records = resp[1]

            for item in records:
                try:
                    all_data.append({
                        "indicator": item["indicator"]['value'],
                        'country_iso3': item.get('countryiso3code'),
                        'country_name': item['country']['value'],
                        'year': int(item['date']) if item['date'] else None,
                        'value': float(item['value']) if item['value'] else None,
                        'load_time': datetime.now(),
                        'source': 'WorldBank'
                    })
                except Exception:
                    continue

            print(f"Page {p} is done")
            time.sleep(0.1)

        except Exception as e:
            print(f"Error on page {p}: {e}")
            continue

    return all_data

def run():
    try:
        data = extract(10)

        if not data:
            print("No data collected.")
            return

        df = pd.DataFrame(data)
        df.to_sql('worldbank_raw', engine, if_exists='replace', index=False)
        print(" data is loaded 'worldbank_raw'")

        sql = """
        DROP TABLE IF EXISTS worldbank_country_total;
        CREATE TABLE worldbank_country_total AS
        SELECT 
            country_iso3,
            MAX(country_name) as country_name,
            SUM(value) as total_population_sum_all_years,
            MIN(year) as min_year,
            MAX(year) as max_year,
            COUNT(year) as years_cnt,
            MIN(value) as min_value,
            MAX(value) as max_value,
            AVG(value) as avg_value
        FROM worldbank_raw
        WHERE value IS NOT NULL
        GROUP BY country_iso3;
        """

        with engine.begin() as conn:
            conn.execute(text(sql))
        print("'worldbank_country_total' is ready")

    except Exception as e:
        print(f"Error in run process: {e}")

if __name__ == "__main__":
    run()