from app.scrapers.MapsScraper import mapsscraper_main
from app.scrapers.justdialScraper import justdial_scraper_main

city = "Thane"

core_services = [
    "waterproofing contractor",
    "waterproofing services",
    "waterproofing company",
    "waterproofing solutions",
    "building waterproofing",
    "waterproofing chemical dealer"
]

thane_localities = [
    "Thane West",
    "Thane East",
    "Ghodbunder Road",
    "Hiranandani Estate",
    "Majiwada",
    "Kasarvadavali",
    "Kolshet Road",
    "Vartak Nagar",
    "Wagle Estate",
    "Kapurbawdi",
    "Manpada",
    "Balkum",
    "Pokhran Road",
    "Naupada",
    "Pachpakhadi",
    "Kopri",
    "Brahmand",
    "Patlipada",
    "Louis Wadi",
    "Kalwa"
]

segment_modifiers = [
    "terrace",
    "roof",
    "bathroom",
    "wall leakage",
    "basement",
    "water tank",
    "industrial",
    "epoxy grouting",
    "dampness"
]

# Construct the broad query list
queries = []

# A. Core Services x Main Thane Zones
for service in core_services:
    for area in ["", "Thane West", "Thane East"]:
        query = f"{service} {area} {city}".replace("  ", " ").strip()
        queries.append(query)

# B. Micro-locality Coverage (using the top 2 highest-volume terms)
for area in thane_localities:
    queries.append(f"waterproofing contractor {area} {city}")
    queries.append(f"waterproofing services {area} {city}")

# C. Segment / Specialty Queries (Terrace, Bathroom, Industrial, etc.)
for mod in segment_modifiers:
    queries.append(f"{mod} waterproofing {city}")
    queries.append(f"{mod} waterproofing Thane West")
    queries.append(f"{mod} waterproofing Thane East")

# D. High-Intent Queries
high_intent_queries = [
    f"top waterproofing contractors in {city}",
    f"best waterproofing services in Thane West",
    f"best waterproofing services in Thane East",
    f"terrace leakage repair {city}",
    f"wall seepage treatment {city}",
    f"Dr Fixit waterproofing contractor {city}",
    f"industrial waterproofing contractor Wagle Estate {city}"
]
queries.extend(high_intent_queries)

# Deduplicate while preserving a clean list
queries = list(set(queries))

print(f"Generated {len(queries)} unique search queries for Waterproofing Businesses in {city}.")

print("Entering Google Maps Scraper...")
response = mapsscraper_main(queries)
print("Google Maps Response Controller: - ", response)

# print("Entering JustDial Scraper...")
# response2 = justdial_scraper_main(queries)
# print("JustDial Response Controller: - ", response2)