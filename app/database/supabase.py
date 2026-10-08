import os
from dotenv import load_dotenv
from supabase import create_client, Client

# 1. Load environment variables from the .env file
load_dotenv()

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")

# 2. Safety check to ensure variables loaded correctly
if not url or not key:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY. Make sure you have a .env file in your root folder!")

# 3. Create the client
supabase: Client = create_client(url, key)

def save_businesses(data_list):
    try:
        response = supabase.table("businesses").upsert(
            data_list, 
            on_conflict="source_url"
        ).execute()
        
        return response
    except Exception as e:
        print(f"\n❌ SUPABASE ERROR: {str(e)}\n")
        raise e