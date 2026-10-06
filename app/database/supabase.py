import os

from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)

def save_businesses(businesses):
    response = (
        supabase
        .table("businesses")
        .upsert(
            businesses,
            on_conflict="source_url"
        )
        .execute()
    )

    return response