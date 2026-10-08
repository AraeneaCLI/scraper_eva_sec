import time
import re
import math
from datetime import datetime
from pathlib import Path
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.scrapers.MapsScraper import scrape_worker

def clean_and_enrich_data(df):
    """
    Improves data functionality by cleaning existing columns and generating new ones.
    """
    if df.empty:
        return df

    print("Cleaning and enriching data...")

    # 1. Add Scrape Timestamp
    df["scraped_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 2. Clean Phone Numbers (Keep only digits and '+')
    def clean_phone(phone):
        if pd.isna(phone) or phone == "Not available":
            return None
        return re.sub(r'[^\d+]', '', str(phone))
    
    df["phone_clean"] = df["phone"].apply(clean_phone)

    # 3. Clean Website URLs (Ensure http prefix, remove trailing slashes)
    def clean_website(url):
        if pd.isna(url) or url == "Not available":
            return None
        url = str(url).strip()
        if not url.startswith('http'):
            url = 'https://' + url
        return url.rstrip('/')
    
    df["website_clean"] = df["website"].apply(clean_website)

    # 4. Extract Postal Code / PIN Code from Address (assumes 5 or 6 digit codes)
    def extract_zip(address):
        if pd.isna(address) or address == "Not available":
            return None
        # Looks for 5-6 consecutive digits at the end of string or separated by spaces
        match = re.search(r'\b(\d{5,6})\b', str(address))
        return match.group(1) if match else None

    df["postal_code"] = df["address"].apply(extract_zip)

    # 5. Extract City/State context (Very basic heuristic based on comma separation)
    def extract_city(address):
        if pd.isna(address) or address == "Not available":
            return None
        parts = [p.strip() for p in str(address).split(',')]
        # Usually the city is the second to last or third to last item in Maps addresses
        if len(parts) >= 3:
            # Strip zip codes from the state/city part
            return re.sub(r'\d+', '', parts[-2]).strip()
        return None

    df["inferred_city"] = df["address"].apply(extract_city)

    # 6. Generate a 'Lead Score' to rank the best prospects
    # Formula: Rating * log(Reviews) -> rewards high rating but accounts for review volume
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0)
    df["reviews"] = pd.to_numeric(df["reviews"], errors="coerce").fillna(0)
    
    df["lead_score"] = df.apply(
        lambda row: round(row["rating"] * math.log1p(row["reviews"]), 2) if row["reviews"] > 0 else 0, 
        axis=1
    )

    # 7. Reorder columns for better readability
    cols = [
        "name", "lead_score", "rating", "reviews", "category", 
        "phone", "phone_clean", "website_clean", "address", 
        "inferred_city", "postal_code", "source_url", "scraped_at"
    ]
    # Include any original columns that might have been missed
    for c in df.columns:
        if c not in cols:
            cols.append(c)

    return df[cols]


def test_scrape_from_csv(input_csv, output_csv, test_limit=None):
    """
    Reads basic business data from a CSV, runs the scrape_worker 
    to fetch detailed information, enriches the data, and saves to a new CSV.
    """
    print(f"Reading input data from: {input_csv}")
    
    if not Path(input_csv).exists():
        print(f"File not found: {input_csv}")
        return

    df = pd.read_csv(input_csv)
    
    # Apply limit if specified (None means scrape everything)
    if test_limit and len(df) > test_limit:
        print(f"Limiting scrape to the first {test_limit} rows...")
        df = df.head(test_limit)
    else:
        print(f"Scraping ALL {len(df)} rows found in the CSV...")

    rows = df.to_dict("records")
    detailed_results = []
    
    print(f"Starting detailed scrape for {len(rows)} businesses...")
    
    # Use ThreadPoolExecutor to run workers concurrently
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(scrape_worker, row): row for row in rows}

        for index, future in enumerate(as_completed(futures), start=1):
            row = futures[future]
            try:
                details = future.result()
                detailed_results.append(details)
                print(f"[{index}/{len(rows)}] Successfully scraped: {details['name']} - Phone: {details.get('phone', 'N/A')}")
            except Exception as e:
                print(f"[{index}/{len(rows)}] ERROR processing {row.get('name', 'Unknown')}: {e}")

    # Convert to DataFrame
    final_df = pd.DataFrame(detailed_results)
    
    # Apply enrichment and feature generation
    final_df = clean_and_enrich_data(final_df)
    
    # Sort by Lead Score to put the best prospects at the top
    if "lead_score" in final_df.columns:
        final_df = final_df.sort_values(by="lead_score", ascending=False)

    # Create output directory if it doesn't exist
    Path(output_csv).parent.mkdir(parents=True, exist_ok=True)
    
    final_df.to_csv(output_csv, index=False)
    print("\n" + "="*60)
    print(f"SCRAPE COMPLETE. Extracted {len(final_df)} businesses.")
    print(f"Results with new columns saved to: {output_csv}")


if __name__ == "__main__":
    # Define your test paths
    TEST_INPUT_CSV = "data/raw/maps.csv"
    TEST_OUTPUT_CSV = "data/output/detailed_enriched_results.csv"
    
    # test_limit=None ensures it runs through the ENTIRE dataset
    test_scrape_from_csv(TEST_INPUT_CSV, TEST_OUTPUT_CSV, test_limit=None)