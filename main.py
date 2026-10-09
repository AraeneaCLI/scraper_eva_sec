from app.scrapers.MapsScraper import mapsscraper_main
from app.scrapers.justdialScraper import justdial_scraper_main
from app.scrapers.business_scraper import process_businesses_from_supabase

# Change to the core product, let the modifiers do the work
service = "aluminium wire mesh"

# Define a list of cities
cities = [
    "Australia",
    "Wollongong, New South Wales", 
    "Whyalla, South Australia", 
    "Newcastle, New South Wales", 
    "Melbourne, Victoria", 
    "Sydney, New South Wales"
]

# 1. Broad Intent - Strictly restricted to Manufacturers/Factories
general_modifiers = ["manufacturers", "manufacturer", "manufacturing company", "factory", "producers"]

# 2. B2B / Scale Intent (Optional: Wholesale/Bulk manufacturers)
b2b_modifiers = [
    "industrial", "wholesale", "bulk"
]

# Construct the massive query list
queries = []

for city in cities:
    
    # Generate Core Manufacturing Queries (e.g., "aluminium wire mesh manufacturers melbourne")
    for mod in general_modifiers:
        queries.append(f"{service} {mod} {city}")
        
    # Generate B2B/Wholesale Queries (Uncomment to use)
    # for b2b in b2b_modifiers:
    #     queries.append(f"{b2b} {service} manufacturers {city}")
    #     queries.append(f"{b2b} {service} suppliers {city}")

    # Add High-Intent long-tail keywords (Restricted to manufacturers)
    high_intent_queries = [
        f"top {service} manufacturers {city}",
        f"best {service} manufacturers {city}",
        f"industrial {service} manufacturers {city}"
    ]
    queries.extend(high_intent_queries)

# Deduplicate just in case
queries = list(set(queries))

print(f"Generated {len(queries)} unique search queries for {service.title()} across {len(cities)} cities.")

print("Entering Google Maps Scraper...")
response = mapsscraper_main(queries)
print("Google Maps Response Controller: - ", response)

print("Entering Supabase Business Scraper...")
process_businesses_from_supabase()

# print("Entering JustDial Scraper...")
# response2 = justdial_scraper_main(queries)
# print("JustDial Response Controller: - ", response2)