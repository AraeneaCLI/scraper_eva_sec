import time
import re
import csv
import os
from pathlib import Path
from app.database.convex import save_businesses

from pyvirtualdisplay import Display
import undetected_chromedriver as uc
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from dotenv import load_dotenv

# Assuming these are correctly defined in your selectors file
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

load_dotenv()  # Load environment variables from .env file
REVIEW_THRESHOLD = 0

# SUPABASE_URL = os.getenv("SUPABASE_URL")
# SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# if not SUPABASE_URL or not SUPABASE_KEY:
#     raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in environment variables. Make sure your .env file is set up.")

# supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

BASE_DIR = Path(__file__).resolve().parent.parent.parent 
OUTPUT_DIR = BASE_DIR / "data" / "output"
OUTPUT_FILE = OUTPUT_DIR / "maps_businesses.csv"

POSSIBLE_CATEGORIES = [
    "Base Metals and Articles of Base Metal",
    # "aluminum wire mesh",
    "Base Metals and Articles of Base Metal manufacturer",
    # "wire mesh supplier",
    "Base Metals and Articles of Base Metal manufacturer",
    "Base Metals and Articles of Base Metal mesh",
    # "wire weaving",
    # "industrial mesh",
    # "wire drawing",
    "Base Metals and Articles of Base Metal supplier",
    "suppliers"
]

def init_driver():
    """Initializes and returns the Selenium WebDriver using undetected-chromedriver for Linux VM."""
    options = uc.ChromeOptions()
    
    # Do NOT use headless mode. The virtual display handles hiding the browser.
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    
    # 1. Provide the exact path to Google Chrome on Ubuntu
    CHROME_PATH = "/usr/bin/google-chrome"
    
    # 2. Initialize undetected_chromedriver with the path
    driver = uc.Chrome(
        options=options,
        browser_executable_path=CHROME_PATH
    )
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
        # Ignore sub-element extraction errors, fallback to basic name/url
        pass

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
    time.sleep(2) # Give the page a moment to breathe
    
    # 1. Handle annoying Google Cookie/Consent Popups that block the screen on VMs
    try:
        cookie_buttons = driver.find_elements(By.XPATH, '//button[.//span[contains(text(), "Accept all") or contains(text(), "I agree")]]')
        if cookie_buttons:
            print("[VERBOSE] Cookie consent popup detected. Accepting...")
            cookie_buttons[0].click()
            time.sleep(2)
    except Exception:
        pass
    
    # 2. Safely look for the search box
    try:
        search_box = wait.until(EC.presence_of_element_located(SEARCH_BOX_SELECTOR))
        search_box.clear()
        search_box.send_keys(query + "\n")
    except TimeoutException:
        print("❌ [VERBOSE] Timeout: Could not find the search box.")
        driver.save_screenshot(f"error_searchbox.png")
        print("📸 Saved screenshot to error_searchbox.png")
        return {}

    time.sleep(4)
    
    # 3. Safely look for the results panel
    print(f"[VERBOSE] Waiting for results panel...")
    try:
        wait.until(EC.presence_of_element_located(RESULTS_PANEL_SELECTOR))
    except TimeoutException:
        print(f"⚠️ [VERBOSE] Timeout: No results panel found for '{query}'. Google may have returned 0 results, a single exact match, or a CAPTCHA.")
        driver.save_screenshot(f"error_nopanel_{query.replace(' ', '_')}.png")
        print(f"📸 Saved screenshot to error_nopanel_{query.replace(' ', '_')}.png")
        return {}
    
    businesses_dict = {}
    no_new_results_count = 0
    
    for scroll_number in range(60):
        elements = driver.find_elements(*BUSINESS_SELECTOR)
        
        if not elements:
            time.sleep(2)
            continue

        current_batch_added = 0
        
        for el in elements:
            try:
                url = el.get_attribute("href")
                if not url or url in businesses_dict:
                    continue
                
                info = extract_basic_info(el)
                if info:
                    businesses_dict[url] = info
                    current_batch_added += 1
                    print(f"[DEBUG] Extracted: '{info['name']}' | Reviews: {info['reviews']}")
                    
            except StaleElementReferenceException:
                continue
            except Exception:
                pass
                
        current_total = len(businesses_dict)
        print(f"[VERBOSE] Scroll {scroll_number + 1}: {len(elements)} visible in DOM | {current_total} total unique collected")
        
        if current_batch_added == 0:
            no_new_results_count += 1
        else:
            no_new_results_count = 0
            
        if no_new_results_count >= 5:
            print("[VERBOSE] No new businesses found after multiple attempts. Stopping scroll.")
            break
            
        try:
            driver.execute_script("arguments[0].scrollIntoView(true);", elements[-1])
        except Exception:
            pass
        
        time.sleep(2.5) 
        
    return businesses_dict

def search_worker(query):
    """Runs one Google Maps search using its own Chrome driver."""
    print(f"\n{'='*60}\n[VERBOSE] STARTING SEARCH WORKER FOR: {query}\n{'='*60}")
    driver, wait = init_driver()
    try:
        return collect_initial_businesses(driver, wait, query)
    except Exception as e:
        print(f"❌ [VERBOSE] ERROR searching '{query}': {e}")
        # Save a screenshot for unexpected exceptions
        safe_query = "".join([c for c in query if c.isalpha() or c.isdigit() or c==' ']).rstrip()
        driver.save_screenshot(f"error_fatal_{safe_query.replace(' ', '_')}.png")
        print(f"📸 Saved screenshot of the error to check what went wrong.")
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
            "rating": row.get("rating", "N/A"),
            "reviews": row.get("reviews", "N/A"),
            "category": "Error",
            "address": "Not available",
            "phone": "Not available",
            "website": "Not available",
            "source": "Google Maps",
            "source_url": row.get("url", "N/A"),
            "error": str(e)
        }
    finally:
        driver.quit()

def insert_to_supabase(data_dict, table_name="businesses"):
    """Inserts the scraped dictionary into a Supabase table."""
    try:
        data, count = supabase.table(table_name).insert(data_dict).execute()
        print(f"[VERBOSE] Successfully inserted {data_dict['name']} into Supabase.")
    except Exception as e:
        print(f"❌ [VERBOSE] Failed to insert {data_dict['name']} into Supabase: {e}")

def append_to_csv(data_dict, filepath):
    """Appends a single dictionary to the CSV in real-time."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    file_exists = os.path.isfile(filepath)

    with open(filepath, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data_dict.keys())
        if not file_exists:
            writer.writeheader()
        writer.writerow(data_dict)
    print(f"[VERBOSE] Successfully wrote {data_dict['name']} to CSV.")

def mapsscraper_main(queries):
    # 1. Start the virtual display before running any Chrome instances
    display = Display(visible=0, size=(1920, 1080))
    display.start()
    
    start_time = time.perf_counter()
    
    # Global set to track URLs we've already scraped to avoid duplicates across different queries
    processed_urls = set() 
    
    try:
        print(f"[VERBOSE] Starting Orchestrator. Total queries: {len(queries)}")
        
        # Iterate over each query one by one
        for query_str in queries:
            
            # --- PHASE 1: Find all businesses matching this specific query ---
            query_results = search_worker(query_str)
            print(f"[VERBOSE] Finished basic search for '{query_str}'. Found {len(query_results)} total raw businesses.")

            # Filter businesses based on reviews AND ensure we haven't processed them already
            filtered_rows = [
                info for url, info in query_results.items() 
                if info.get("reviews") is not None 
                and info["reviews"] >= REVIEW_THRESHOLD
                and url not in processed_urls
            ]
            
            print(f"[VERBOSE] Businesses passing review threshold and new to DB: {len(filtered_rows)}")

            # --- PHASE 2: Scrape details and insert immediately for this specific query ---
           # At the top of MapsScraper.py:
# from app.db.convex import save_businesses  (adjust path to your convex.py)

            if filtered_rows:
                print(f"\n[VERBOSE] Starting Detailed Scraping and Saving for '{query_str}'...")
                query_businesses = []
                
                for index, row in enumerate(filtered_rows, start=1):
                    print(f"\n[VERBOSE] --- Processing Business {index} of {len(filtered_rows)} for current query: {row['name']} ---")
                    
                    details = scrape_worker(row)
                    
                    if "error" not in details:
                        print(f"[VERBOSE] Successfully scraped details for {details['name']}.")
                        
                        try:
                            append_to_csv(details, OUTPUT_FILE)
                        except Exception as csv_err:
                            print(f"❌ [VERBOSE] CSV WRITE ERROR: {csv_err}")
                        
                        # Ensure source_url is present for Convex upsert deduplication
                        details.setdefault("source_url", row["url"])
                        clean_details = {k: v for k, v in details.items() if v is not None}
                        query_businesses.append(clean_details)
                        
                        # Add to our tracker so we don't scrape this exact same URL if another query finds it
                        processed_urls.add(row['url'])
                    else:
                        print(f"⚠️ [VERBOSE] Scrape Error skipped DB/CSV for {row['name']}: {details['error']}")
                
                # Batch save all scraped businesses for this query to Convex
                if query_businesses:
                    print(f"\n[VERBOSE] Saving {len(query_businesses)} businesses for '{query_str}' to Convex...")
                    try:
                        res = save_businesses(query_businesses)
                        print(f"✅ [VERBOSE] Convex Saved for '{query_str}': {res}")
                    except Exception as db_err:
                        print(f"❌ [VERBOSE] CONVEX WRITE ERROR for '{query_str}': {db_err}")
            else:
                print(f"[VERBOSE] No businesses to process for '{query_str}'. Moving to next query.")

        elapsed = time.perf_counter() - start_time
        print(f"\n{'='*60}\n[VERBOSE] Total execution time: {elapsed:.2f} seconds\n{'='*60}")

    except Exception as e:
        print(f"❌ [VERBOSE] CRITICAL ERROR in mapsscraper_main: {e}")
    finally:
        # 2. Safely close the virtual display no matter what happens
        display.stop()