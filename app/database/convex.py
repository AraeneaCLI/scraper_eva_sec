import os
from dotenv import load_dotenv
from convex import ConvexClient

# 1. Load environment variables from the .env file
load_dotenv()

url = os.environ.get("CONVEX_URL")

# 2. Safety check to ensure variable loaded correctly
if not url:
    raise ValueError("Missing CONVEX_URL. Make sure you have a .env file in your root folder!")

# 3. Create the client
client = ConvexClient(url)

ALLOWED_FIELDS = {
    "name",
    "rating",
    "reviews",
    "category",
    "address",
    "phone",
    "website",
    "source",
    "source_url",
    "scraped_emails",
    "scraped_phones",
    "social_urls",
    "notes",
}


def _clean_record(record: dict) -> dict:
    """Remove None values and unknown keys so Convex validation passes."""
    return {
        k: v
        for k, v in record.items()
        if k in ALLOWED_FIELDS and v is not None
    }


def save_businesses(data_list: list[dict], batch_size: int = 50) -> dict:
    if not data_list:
        return {"inserted": 0, "updated": 0, "total": 0}

    cleaned = [_clean_record(item) for item in data_list]
    totals = {"inserted": 0, "updated": 0, "total": 0}

    try:
        for i in range(0, len(cleaned), batch_size):
            batch = cleaned[i : i + batch_size]
            res = client.mutation(
                "businesses:batchUpsertBusinesses",
                {"businesses": batch},
            )
            totals["inserted"] += res.get("inserted", 0)
            totals["updated"] += res.get("updated", 0)
            totals["total"] += res.get("total", 0)

        return totals
    except Exception as e:
        print(f"\n❌ CONVEX ERROR: {str(e)}\n")
        raise e