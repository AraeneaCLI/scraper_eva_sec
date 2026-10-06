import time
import re
from pathlib import Path
import pandas as pd
from concurrent.futures import ThreadPoolExecutor, as_completed
# from app.database.supabase import save_businesses

from selenium import webdriver
from selenium.webdriver.chrome.options import Options  # <-- Added this import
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

REVIEW_THRESHOLD = 15
POSSIBLE_CATEGORIES = [
    "Waterproofing service", "Waterproofing contractor",
    "Construction company", "Roofing contractor",
    "General contractor", "Contractor"
]
RAW_FILE = Path("data/raw/maps.csv")
OUTPUT_FILE = Path("data/output/maps_businesses.csv")

def init_driver():
    """Initializes and returns the Selenium WebDriver and Wait objects in Headless mode."""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")  # Modern headless mode
    chrome_options.add_argument("--disable-gpu")   # Applicable for windows os only
    chrome_options.add_argument("--no-sandbox")    # Bypass OS security model (fixes crashes in docker/linux)
    chrome_options.add_argument("--disable-dev-shm-usage") # Overcome limited resource problems
    chrome_options.add_argument("--window-size=1920,1080") # Set window size (crucial for Maps rendering & scrolling)
    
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
        
        # Extract Rating
        rating_elements = card.find_elements(*RATING_SELECTOR)
        if rating_elements:
            try:
                rating = float(rating_elements[0].text.strip())
            except ValueError:
                pass
        
        # Extract Reviews
        review_elements = card.find_elements(*REVIEW_SELECTOR)
        if review_elements:
            match = re.search(r"\d[\d,]*", review_elements[0].text.strip())
            if match:
                reviews = int(match.group().replace(",", ""))
                
    except Exception:
        pass # If we fail to get rating/reviews, we still return name and url

    return {
        "name": name,
        "rating": rating,
        "reviews": reviews,
        "url": url
    }

def collect_initial_businesses(driver, wait, query):
    """Searches for a query, scrolls the results panel, and returns a dict of basic business data."""
    print(f"\n{'='*60}\nSEARCHING: {query}\n{'='*60}")
    driver.get("https://www.google.com/maps")
    
    search_box = wait.until(EC.presence_of_element_located(SEARCH_BOX_SELECTOR))
    search_box.clear()
    search_box.send_keys(query + "\n")
    time.sleep(4)
    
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
        print(f"Scroll {scroll_number + 1}: {len(elements)} visible | {current_total} unique collected")
        
        if current_total == previous_total:
            no_new_results_count += 1
        else:
            no_new_results_count = 0
            
        previous_total = current_total

        if no_new_results_count >= 4:
            print("No new businesses found. Stopping this search.")
            break
            
        old_count = len(elements)

        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight;",results_panel)

        try:
            WebDriverWait(driver, 5).until(lambda d: len(d.find_elements(*BUSINESS_SELECTOR)) > old_count)
        except:
            pass
        
    return businesses_dict

def search_worker(query):
    """Runs one Google Maps search using its own Chrome driver."""
    driver, wait = init_driver()

    try:
        return collect_initial_businesses(driver, wait, query)

    except Exception as e:
        print(f"ERROR searching '{query}': {e}")
        return {}

    finally:
        driver.quit()

def scrape_detailed_info(driver, basic_data):
    """Navigates to a specific business URL and extracts deep details (address, phone, website)."""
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

def mapsscraper_main(queries):
    """Main execution orchestrator."""
    start_time = time.perf_counter()
    all_collected_businesses = {}
    search_start = time.perf_counter()

    try:
        QUERY_WORKERS = 3

        with ThreadPoolExecutor(max_workers=QUERY_WORKERS) as executor:
            futures = {
                executor.submit(search_worker, query): query
                for query in queries
            }

            for future in as_completed(futures):
                query = futures[future]

                try:
                    query_results = future.result()
                    all_collected_businesses.update(query_results)

                    print(
                        f"Finished query: {query} | "
                        f"Found: {len(query_results)}"
                    )

                except Exception as e:
                    print(f"ERROR processing query '{query}': {e}")

        search_time = time.perf_counter() - search_start
        print(f"\nPhase 1 - Search completed in {search_time:.2f} seconds")

        df = pd.DataFrame(all_collected_businesses.values())
        if not df.empty:
            df.to_csv(RAW_FILE, index=False)
            print(f"\nSaved {len(df)} total businesses to {RAW_FILE}")
        else:
            print(f"\nNo businesses found for queries: {queries}")

        # 2. Filter businesses
        filtered_df = df[df["reviews"] > REVIEW_THRESHOLD].copy()
        print(f"Businesses with > {REVIEW_THRESHOLD} reviews: {len(filtered_df)}")

        # 3. Phase Two: Scrape deep details for filtered businesses
        detailed_results = []
        rows = filtered_df.to_dict("records")

        MAX_WORKERS = 3

        if rows:
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {
                    executor.submit(scrape_worker, row): row
                    for row in rows
                }

                for index, future in enumerate(as_completed(futures), start=1):
                    row = futures[future]

                    try:
                        details = future.result()
                        detailed_results.append(details)

                        print(
                            f"[{index}/{len(rows)}] "
                            f"{details['name']} | "
                            f"Rating: {details['rating']} | "
                            f"Reviews: {details['reviews']}"
                        )

                    except Exception as e:
                        print(f"ERROR processing {row['name']}: {e}")
        else:
            print("No businesses met the review threshold for detailed scraping.")

        # 4. Save Final Output
        final_df = pd.DataFrame(detailed_results)
        if not final_df.empty:
            final_df.drop_duplicates(subset=["source_url"], inplace=True)
            final_df.sort_values(by="reviews", ascending=False, inplace=True)
        final_df.to_csv(OUTPUT_FILE, index=False)

        print("\n" + "=" * 60)
        print(f"FINAL RESULTS SAVED: {OUTPUT_FILE}")
        print(final_df.head(10).to_string(index=False))

        # Save to Supabase
        records = final_df.to_dict("records")
        # save_businesses(records)
        print(f"Uploaded {len(records)} businesses to Supabase")

        elapsed = time.perf_counter() - start_time
        print(f"\nTotal execution time: {elapsed:.2f} seconds")

    except Exception as e:
        print(f"ERROR in mapsscraper_main: {e}")