import time
import traceback
from app.scrapers.MapsScraper import mapsscraper_main
# from app.scrapers.justdialScraper import justdial_scraper_main
from app.scrapers.business_scraper import process_businesses_from_supabase

def generate_search_queries(service):
    """Generates optimized Google Maps search queries."""
    
    # Simplified cities: Maps prefers "Melbourne" over "Melbourne, Victoria"
    cities = [
        "Ajman free zone", 
        "Sharjah", 
        "Al hamriyah", 
        "Dubai", 
        "Umm Al Quwain", 
#         "Sydney",
#         "Acton",
# "Ainslie",
# "Amaroo",
# "Aranda",
# "Banks",
# "Barton",
# "Belconnen",
# "Bonner",
# "Bonython",
# "Braddon",
# "Bruce",
# "Calwell",
# "Campbell",
# "Canberra",
# "Casey",
# "Chapman",
# "Charnwood",
# "Chifley",
# "Chisholm",
# "City",
# "Conder",
# "Cook",
# "Coombs",
# "Crace",
# "Curtin",
# "Deakin",
# "Dickson",
# "Downer",
# "Duffy",
# "Dunlop",
# "Evatt",
# "Fadden",
# "Farrer",
# "Fisher",
# "Florey",
# "Flynn",
# "Forde",
# "Forrest",
# "Franklin",
# "Fraser",
    ]

    # Google Maps prefers standard business categories. 
    # "Manufacturer" and "Factory" work well. "Manufacturing company" usually fails.
    modifiers = ["Manufacturing company", "manufacturers", "factory", "industrial"]

    queries = []
    
    for city in cities:
        for mod in modifiers:
            # If modifier is empty, just search "service city" (highest converting query)
            if mod == "":
                queries.append(f"{service} {city}")
            else:
                queries.append(f"{service} {mod} {city}")

    # Deduplicate queries to save execution time
    unique_queries = list(set(queries))
    print(f"[*] Generated {len(unique_queries)} optimized search queries for '{service.title()}'.")
    
    return unique_queries

def main():
    print("="*60)
    print("🚀 STARTING BUSINESS SCRAPING PIPELINE")
    print("="*60)

    service = "Base Metals and Articles of Base Metal"
    queries = generate_search_queries(service)

    # ---------------------------------------------------------
    # PHASE 1: GOOGLE MAPS SCRAPER
    # ---------------------------------------------------------
    print("\n[PHASE 1] Entering Google Maps Scraper...")
    try:
        response = mapsscraper_main(queries)
        print(f"[+] Google Maps Scraper Completed. Response: {response}")
    except Exception as e:
        print(f"[-] ERROR in Google Maps Scraper: {e}")
        traceback.print_exc()
        print("[-] Skipping to the next scraper...")

    # Optional delay to let the VM cool down / free up RAM between heavy browser sessions
    time.sleep(3)

    # ---------------------------------------------------------
    # PHASE 2: JUSTDIAL SCRAPER (Commented Out)
    # ---------------------------------------------------------
    # print("\n[PHASE 2] Entering JustDial Scraper...")
    # try:
    #     response2 = justdial_scraper_main(queries)
    #     print(f"[+] JustDial Scraper Completed. Response: {response2}")
    # except Exception as e:
    #     print(f"[-] ERROR in JustDial Scraper: {e}")

    # ---------------------------------------------------------
    # PHASE 3: SUPABASE / WEBSITE DEEP SCRAPER
    # ---------------------------------------------------------
    print("\n[PHASE 3] Entering Supabase Website Contact Scraper...")
    try:
        process_businesses_from_supabase()
        print("[+] Supabase Business Scraper Completed.")
    except Exception as e:
        print(f"[-] ERROR in Supabase Scraper: {e}")
        traceback.print_exc()

    print("\n" + "="*60)
    print("🏁 PIPELINE EXECUTION FINISHED")
    print("="*60)

if __name__ == "__main__":
    main()