import csv
import time
import os
from pathlib import Path
from pyvirtualdisplay import Display

from app.database.supabase import save_businesses

# Import your existing scraping and saving functions from your main file
# (Adjust 'app.scrapers.MapsScraper' to match your actual file structure)
from app.scrapers.MapsScraper import scrape_worker, append_to_csv

BASE_DIR = Path(__file__).resolve().parent.parent.parent 
# The CSV containing the results from Phase 1
INPUT_FILE = BASE_DIR / "data" / "output" / "maps_businesses_basic.csv" 
# The final CSV where detailed data will be written
OUTPUT_FILE = BASE_DIR / "data" / "output" / "maps_businesses_detailed.csv" 

def run_detailed_scraper(input_csv, output_csv):
    """Reads basic business data from a CSV, scrapes details, and saves to DB/CSV."""
    if not input_csv.exists():
        print(f"❌ [VERBOSE] Input file not found at: {input_csv}")
        return

    # 1. Read businesses from the input CSV
    rows_to_process = []
    with open(input_csv, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert string numbers back to int/float for the scraper logic
            try:
                row["reviews"] = int(row.get("reviews", 0))
            except ValueError:
                row["reviews"] = 0
                
            try:
                row["rating"] = float(row.get("rating", 0.0))
            except ValueError:
                row["rating"] = None
                
            rows_to_process.append(row)

    if not rows_to_process:
        print("[VERBOSE] No rows found in the input CSV.")
        return

    print(f"[VERBOSE] Loaded {len(rows_to_process)} businesses for detailed scraping.")

    # 2. Start Virtual Display for VM compatibility
    display = Display(visible=0, size=(1920, 1080))
    display.start()
    
    start_time = time.perf_counter()

    try:
        # 3. Iterate and run the Phase 2 logic
        for index, row in enumerate(rows_to_process, start=1):
            print(f"\n[VERBOSE] --- Processing Business {index} of {len(rows_to_process)}: {row.get('name', 'Unknown')} ---")
            
            # Scrape deep details using the function from your main file
            details = scrape_worker(row)
            
            if "error" not in details:
                print(f"[VERBOSE] Successfully scraped details for {details['name']}.")
                
                # Save to CSV
                try:
                    append_to_csv(details, output_csv)
                except Exception as csv_err:
                    print(f"❌ [VERBOSE] CSV WRITE ERROR: {csv_err}")
                
                # Save to Supabase DB
                try:
                    save_businesses([details])
                    print(f"✅ [VERBOSE] DB Save SUCCESS for {details['name']}")
                except Exception as db_err:
                    print(f"❌ [VERBOSE] DB SAVE FAILED for {details['name']}: {db_err}")
            else:
                print(f"⚠️ [VERBOSE] Scrape Error skipped DB/CSV for {row['name']}: {details['error']}")

    except Exception as e:
        print(f"❌ [VERBOSE] CRITICAL ERROR in detailed scraper: {e}")
    finally:
        # 4. Cleanup
        display.stop()
        elapsed = time.perf_counter() - start_time
        print(f"\n{'='*60}\n[VERBOSE] Total execution time: {elapsed:.2f} seconds\n{'='*60}")

if __name__ == "__main__":
    run_detailed_scraper(INPUT_FILE, OUTPUT_FILE)