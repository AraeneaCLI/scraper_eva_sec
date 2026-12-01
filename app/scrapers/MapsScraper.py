import time
import re
import csv
import os
from pathlib import Path
from app.database.convex import save_businesses 
from convex import ConvexClient

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from app.controller.selectors.maps import (
    SEARCH_BOX_SELECTOR,
    RESULTS_PANEL_SELECTOR,
    BUSINESS_SELECTOR,
    RATING_SELECTOR,
    REVIEW_SELECTOR,
    ADDRESS_SELECTOR,
    PHONE_SELECTOR,
    WEBSITE_SELECTOR
)

REVIEW_THRESHOLD = 0

# FIX 1: Tie OUTPUT_DIR directly to BASE_DIR so it doesn't default to the terminal's active directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent 
OUTPUT_DIR = BASE_DIR / "data" / "output"
OUTPUT_FILE = OUTPUT_DIR / "maps_businesses.csv"

POSSIBLE_CATEGORIES = [
    "aluminium wire mesh",
    "aluminum wire mesh",
    "wire mesh manufacturer",
    # "wire mesh supplier",
    "mesh manufacturer",
    "metal mesh",
    "wire weaving",
    "industrial mesh",
    "wire drawing",
    # "metal supplier",
    "manufacturer"
]

client = ConvexClient(os.environ["CONVEX_URL"])

def init_driver():
    """Initializes and returns the Selenium WebDriver and Wait objects."""
    chrome_options = Options()
    # FIX 2: Disabled headless mode temporarily so you can see if Google is blocking with a consent screen/captcha
    # chrome_options.add_argument("--headless=new") 
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    
    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 15)
    return driver, wait

def extract_basic_info(business_element):
    """Extracts name, URL, rating, and reviews from a search result card."""
    name = business_element.get_attribute("aria-label")
    url = business_element.get_attribute("href")
    
    if not name or not url:
        return None

    rating, reviews = None, 0
    try:
        card = business_element.find_element(By.XPATH, "./ancestor::div[@role='article'][1]")
        
        rating_elements = card.find_elements(*RATING_SELECTOR)
        if rating_elements:
            try:
                rating = float(rating_elements[0].text.strip())
            except ValueError:
                pass
        
        review_elements = card.find_elements(*REVIEW_SELECTOR)
        if review_elements:
            match = re.search(r"\d[\d,]*", review_elements[0].text.strip())
            if match:
                reviews = int(match.group().replace(",", ""))
                
    except Exception:
        pass

    # FIX 3: Added debug print to verify if reviews are being parsed correctly before the threshold filter
    print(f"[DEBUG] Extracted: '{name}' | Reviews found: {reviews}")

    return {
        "name": name,
        "rating": rating,
        "reviews": reviews,
        "url": url
    }

def collect_initial_businesses(driver, wait, query):
    """Searches for a query, scrolls the results panel, and returns a dict of basic business data."""
    print(f"[VERBOSE] Opening Google Maps for query: '{query}'")
    driver.get("https://www.google.com/maps")
    
    search_box = wait.until(EC.presence_of_element_located(SEARCH_BOX_SELECTOR))
    search_box.clear()
    search_box.send_keys(query + "\n")
    time.sleep(4)
    
    print(f"[VERBOSE] Waiting for results panel...")
    results_panel = wait.until(EC.presence_of_element_located(RESULTS_PANEL_SELECTOR))
    
    businesses_dict = {}
    previous_total = 0
    no_new_results_count = 0

    for scroll_number in range(40):
        elements = driver.find_elements(*BUSINESS_SELECTOR)
        
        for el in elements:
            url = el.get_attribute("href")
            if not url or url in businesses_dict:
                continue
            info = extract_basic_info(el)
            if info:
                businesses_dict[url] = info
                
        current_total = len(businesses_dict)
        print(f"[VERBOSE] Scroll {scroll_number + 1}: {len(elements)} visible | {current_total} unique collected")
        
        if current_total == previous_total:
            no_new_results_count += 1
        else:
            no_new_results_count = 0
            
        previous_total = current_total

        if no_new_results_count >= 4:
            print("[VERBOSE] No new businesses found. Stopping this search.")
            break
            
        old_count = len(elements)
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;", results_panel)

        try:
            WebDriverWait(driver, 5).until(lambda d: len(d.find_elements(*BUSINESS_SELECTOR)) > old_count)
        except:
            pass
        
    return businesses_dict

def search_worker(query):
    """Runs one Google Maps search using its own Chrome driver."""
    print(f"\n{'='*60}\n[VERBOSE] STARTING SEARCH WORKER FOR: {query}\n{'='*60}")
    driver, wait = init_driver()
    try:
        return collect_initial_businesses(driver, wait, query)
    except Exception as e:
        print(f"❌ [VERBOSE] ERROR searching '{query}': {e}")
        return {}
    finally:
        driver.quit()
        print(f"[VERBOSE] Closed browser for search worker: {query}")

def scrape_detailed_info(driver, basic_data):
    """Navigates to a specific business URL and extracts deep details."""
    print(f"[VERBOSE] Extracting details from: {basic_data['url']}")
    driver.get(basic_data["url"])
    time.sleep(2.5)
    
    def get_label_text(selector, prefix):
        elements = driver.find_elements(*selector)
        if elements:
            label = elements[0].get_attribute("aria-label")
            if label:
                return label.replace(prefix, "").strip()
        return "Not available"

    address = get_label_text(ADDRESS_SELECTOR, "Address:")
    phone = get_label_text(PHONE_SELECTOR, "Phone:")
    website = get_label_text(WEBSITE_SELECTOR, "Website:")
    
    category = "Not available"
    try:
        page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
        for pos_cat in POSSIBLE_CATEGORIES:
            if pos_cat.lower() in page_text:
                category = pos_cat
                break
    except Exception:
        pass

    return {
        "name": basic_data["name"],
        "rating": basic_data["rating"],
        "reviews": basic_data["reviews"],
        "category": category,
        "address": address,
        "phone": phone,
        "website": website,
        "source": "Google Maps",
        "source_url": basic_data["url"]
    }

def scrape_worker(row):
    """Scrapes one business using its own Chrome driver."""
    driver, wait = init_driver()
    try:
        return scrape_detailed_info(driver, row)
    except Exception as e:
        print(f"❌ [VERBOSE] ERROR scraping detailed info for '{row['name']}': {e}")
        return {
            "name": row["name"],
            "rating": row["rating"],
            "reviews": row["reviews"],
            "category": "Error",
            "address": "Not available",
            "phone": "Not available",
            "website": "Not available",
            "source": "Google Maps",
            "source_url": row["url"],
            "error": str(e)
        }
    finally:
        driver.quit()

def append_to_csv(data_dict, filepath):
    """Appends a single dictionary to the CSV in real-time. Creates headers if file doesn't exist."""
    print(f"[VERBOSE] Attempting to save to CSV: {filepath}")
    
    # Ensure directory exists
    filepath.parent.mkdir(parents=True, exist_ok=True)
    
    file_exists = os.path.isfile(filepath)

    with open(filepath, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data_dict.keys())
        if not file_exists:
            print("[VERBOSE] CSV file does not exist, writing headers...")
            writer.writeheader()
        writer.writerow(data_dict)
    print(f"[VERBOSE] Successfully wrote {data_dict['name']} to CSV.")

def mapsscraper_main(queries):
    """Main execution orchestrator - NO THREADING, STRICTLY SEQUENTIAL."""
    start_time = time.perf_counter()
    all_collected_businesses = {}
    
    try:
        print(f"[VERBOSE] Starting Phase 1: Search Queries. Total queries: {len(queries)}")
        # Phase 1: Collect Basic Info (Sequential)
        for query in queries:
            query_results = search_worker(query)
            all_collected_businesses.update(query_results)
            print(f"[VERBOSE] Finished query: '{query}' | Total accumulated unique businesses: {len(all_collected_businesses)}")

        print(f"\n[VERBOSE] Phase 1 completed. Total unique businesses found: {len(all_collected_businesses)}")

        # Filter businesses in memory
        filtered_rows = [
            info for url, info in all_collected_businesses.items() 
            if info.get("reviews") and info["reviews"] > REVIEW_THRESHOLD
        ]
        
        print(f"[VERBOSE] Businesses passing the > {REVIEW_THRESHOLD} reviews threshold: {len(filtered_rows)}")

        # Phase 2: Scrape Deep Details & Save (Sequential)
        if filtered_rows:
            print(f"\n[VERBOSE] Starting Phase 2: Detailed Scraping and Saving...")
            
            for index, row in enumerate(filtered_rows, start=1):
                print(f"\n[VERBOSE] --- Processing Business {index} of {len(filtered_rows)}: {row['name']} ---")
                
                details = scrape_worker(row)
                
                # Only save if there wasn't a critical scraping error
                if "error" not in details:
                    print(f"[VERBOSE] Successfully scraped details for {details['name']}. Data dict: {details}")
                    
                    # 1. Save to CSV
                    try:
                        append_to_csv(details, OUTPUT_FILE)
                    except Exception as csv_err:
                        print(f"❌ [VERBOSE] CSV WRITE ERROR: {csv_err}")
                    
                    # 2. Try saving to DB
                    print(f"[VERBOSE] Attempting to save to Convex Database...")
                    try:
                        save_businesses([details])
                        print(f"✅ [VERBOSE] DB Save SUCCESS for {details['name']}")
                    except Exception as db_err:
                        print(f"❌ [VERBOSE] DB SAVE FAILED for {details['name']}: {db_err}")
                        
                else:
                    print(f"⚠️ [VERBOSE] Scrape Error skipped DB/CSV for {row['name']}: {details['error']}")
        else:
            print("[VERBOSE] No businesses met the review threshold for detailed scraping. Phase 2 skipped.")

        elapsed = time.perf_counter() - start_time
        print(f"\n{'='*60}\n[VERBOSE] Total execution time: {elapsed:.2f} seconds")
        print(f"[VERBOSE] Check your CSV output at absolute path: {OUTPUT_FILE}\n{'='*60}")

    except Exception as e:
        print(f"❌ [VERBOSE] CRITICAL ERROR in mapsscraper_main: {e}")