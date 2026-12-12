from app.scrapers.MapsScraper import mapsscraper_main
from app.scrapers.justdialScraper import justdial_scraper_main

region = "Vidarbha"

core_services = [
    "solar installation company",
    "solar panel installation",
    "solar repairing services",
    "solar maintenance services",
    "solar EPC company",
    "solar energy contractor",
    "solar panel dealer",
    "rooftop solar installer"
]

vidarbha_cities = [
    "Nagpur",
    "Bhandara",
    "Amravati",
    "Akola",
    "Chandrapur",
    "Wardha",
    "Gondia",
    "Yavatmal",
    "Buldhana",
    "Washim",
    "Gadchiroli",
    "Hinganghat",
    "Kamptee",
    "Umred",
    "Tumsar",
    "Sakoli",
    "Warora",
    "Ballarpur",
    "Khamgaon",
    "Achalpur"
]

nagpur_bhandara_hubs = [
    "MIDC Hingna Nagpur",
    "Butibori MIDC Nagpur",
    "Dharampeth Nagpur",
    "Sitabuldi Nagpur",
    "Wardha Road Nagpur",
    "Manish Nagar Nagpur",
    "MIHAN Nagpur",
    "Wadi Nagpur",
    "Kalmeshwar Nagpur",
    "Bhandara MIDC",
    "Pauni Bhandara",
    "Mohadi Bhandara"
]

segment_modifiers = [
    "rooftop solar",
    "commercial solar",
    "industrial solar",
    "on-grid solar",
    "off-grid solar",
    "hybrid solar",
    "solar inverter repair",
    "solar water heater repair",
    "solar street light"
]

# Construct the broad query list
queries = []

# A. Core Services x Primary Hubs (Nagpur, Bhandara, Vidarbha)
for service in core_services:
    for location in ["Nagpur", "Bhandara", region]:
        query = f"{service} {location}".replace("  ", " ").strip()
        queries.append(query)

# B. City-wise Coverage across Vidarbha (Installation + Repair/Maintenance)
for city in vidarbha_cities:
    queries.append(f"solar installation company {city}")
    queries.append(f"solar panel repair and maintenance {city}")
    queries.append(f"rooftop solar dealer {city}")

# C. Industrial & Micro-Hub Coverage in Nagpur & Bhandara
for hub in nagpur_bhandara_hubs:
    queries.append(f"solar installation company {hub}")
    queries.append(f"industrial solar EPC {hub}")

# D. Segment / Specialty Queries (Rooftop, Inverter Repair, Commercial, etc.)
for mod in segment_modifiers:
    queries.append(f"{mod} Nagpur")
    queries.append(f"{mod} Bhandara")
    queries.append(f"{mod} Vidarbha")

# E. High-Intent & Subsidy Queries (PM Surya Ghar / MSEDCL)
high_intent_queries = [
    "top solar EPC companies in Nagpur",
    "best rooftop solar installer in Nagpur",
    "solar panel cleaning and repair services Nagpur",
    "solar inverter repairing center Nagpur",
    "PM Surya Ghar solar vendor Nagpur",
    "PM Surya Ghar solar installer Bhandara",
    "commercial solar installation Butibori MIDC Nagpur",
    "solar energy companies in Vidarbha Maharashtra",
    "best solar panel dealer in Bhandara"
]
queries.extend(high_intent_queries)

# Deduplicate while preserving insertion order
queries = list(dict.fromkeys(queries))

print(f"Generated {len(queries)} unique search queries for Solar Installation & Repair Businesses in {region}.")

print("Entering Google Maps Scraper...")
response = mapsscraper_main(queries)
print("Google Maps Response Controller: - ", response)

# print("Entering JustDial Scraper...")
# response2 = justdial_scraper_main(queries)
# print("JustDial Response Controller: - ", response2)
