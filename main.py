from app.scrapers.MapsScraper import mapsscraper_main
from app.scrapers.justdialScraper import justdial_scraper_main

city = "Mumbai"

core_services = [
    "property broker",
    "real estate agent",
    "property dealer",
    "real estate consultant",
    "estate agency",
    "property consultant"
]

andheri_localities = [
    "Andheri",
    "Andheri West",
    "Andheri East",
    "Lokhandwala Andheri",
    "Versova Andheri",
    "Oshiwara Andheri",
    "Four Bungalows Andheri",
    "Seven Bungalows Andheri",
    "DN Nagar Andheri",
    "Azad Nagar Andheri",
    "Veera Desai Road Andheri",
    "Marol Andheri",
    "Chakala Andheri",
    "JB Nagar Andheri",
    "MIDC Andheri",
    "Sakinaka Andheri",
    "SEEPZ Andheri",
    "Mahakali Caves Road Andheri",
    "Sahar Road Andheri"
]

segment_modifiers = [
    "residential",
    "commercial",
    "rental",
    "flat",
    "office space",
    "luxury",
    "RERA registered"
]

# Construct the broad query list
queries = []

# A. Core Services x Main Andheri Zones
for service in core_services:
    for area in ["Andheri", "Andheri West", "Andheri East"]:
        queries.append(f"{service} {area} {city}")

# B. Micro-locality Coverage (using the top 2 highest-volume terms)
for area in andheri_localities:
    queries.append(f"real estate agent {area} {city}")
    queries.append(f"property broker {area} {city}")

# C. Segment / Specialty Queries (Commercial, Rental, Residential, etc.)
for mod in segment_modifiers:
    queries.append(f"{mod} property broker Andheri {city}")
    queries.append(f"{mod} real estate agent Andheri West {city}")
    queries.append(f"{mod} real estate agent Andheri East {city}")

# D. High-Intent Queries
high_intent_queries = [
    f"top real estate agents in Andheri {city}",
    f"best property brokers in Andheri West {city}",
    f"best property brokers in Andheri East {city}",
    f"commercial property dealers Andheri East {city}",
    f"flat on rent broker Andheri {city}"
]
queries.extend(high_intent_queries)

# Deduplicate while preserving a clean list
queries = list(set(queries))

print(f"Generated {len(queries)} unique search queries for Property Brokers in Andheri, {city}.")

print("Entering Google Maps Scraper...")
response = mapsscraper_main(queries)
print("Google Maps Response Controller: - ", response)

# print("Entering JustDial Scraper...")
# response2 = justdial_scraper_main(queries)
# print("JustDial Response Controller: - ", response2)
