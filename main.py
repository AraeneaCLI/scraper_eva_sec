from app.scrapers.MapsScraper import mapsscraper_main
from app.scrapers.justdialScraper import justdial_scraper_main
from app.scrapers.business_scraper import process_businesses_from_supabase


# service = input("Enter the core service (e.g., waterproofing, solar, pest control): ").strip().lower()
# city = input("Enter the city name: ").strip().capitalize()

service="aluminium wire mesh manufacturers"
city="melbourne"

# 1. Broad Intent (Who they are)
general_modifiers = ["contractors", "company", "services", "service providers", "experts", "specialists"]


# 4. B2B / Scale Intent (Who they serve)
b2b_modifiers = [
    "industrial", "commercial", "factory", "warehouse", "residential society"
]

# Construct the massive query list
queries = []

# Generate Core Service Queries (e.g., "waterproofing contractors Thane")
for mod in general_modifiers:
    queries.append(f"{service} {mod} {city}")

# Generate Area-Specific Queries (e.g., "terrace waterproofing Thane")
# for area in area_modifiers:
#     queries.append(f"{area} {service} {city}")
#     queries.append(f"{area} {service} contractors {city}")

# Generate Technical Queries (e.g., "chemical waterproofing Thane")
# for tech in technical_modifiers:
#     queries.append(f"{tech} {service} {city}")
    
# Generate B2B/Commercial Queries (e.g., "industrial waterproofing company Thane")
# for b2b in b2b_modifiers:
#     queries.append(f"{b2b} {service} {city}")
#     queries.append(f"{b2b} {service} contractors {city}")

# Add High-Intent / SEO-style long-tail keywords
high_intent_queries = [
    # f"best {service} company in {city}",
    f"top {service} contractors {city}",
    # f"affordable {service} services {city}",
    # f"professional {service} {city}",
    # f"certified {service} experts {city}"
]
queries.extend(high_intent_queries)

# Deduplicate just in case
queries = list(set(queries))

# print(f"Generated {len(queries)} unique search queries for {service.title()} in {city}.")

# print("Entering Google Maps Scraper...")
# response = mapsscraper_main(queries)
# print("Google Maps Response Controller: - ", response)

print("Entering Supabase Business Scraper...")

process_businesses_from_supabase()

# print("Entering JustDial Scraper...")
# response2 = justdial_scraper_main(queries)
# print("JustDial Response Controller: - ", response2)