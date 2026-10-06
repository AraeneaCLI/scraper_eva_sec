import re
import pandas as pd

def normalize_phone(phone):
    """Keep only digits from a phone number."""
    if pd.isna(phone):
        return ""

    phone = re.sub(r"\D", "", str(phone))

    # Keep last 10 digits for Indian numbers
    if len(phone) >= 10:
        return phone[-10:]
    
    return phone

def normalize_text(text):
    """Make text easier to compare."""
    if pd.isna(text):
        return ""

    text = str(text).lower().strip()

    # Remove punctuation and spaces
    text = re.sub(r"[^a-z0-9]", "", text)

    return text

def is_duplicate(new_business, existing_businesses):
    """Check whether a business already exists."""
    new_phone = normalize_phone(new_business.get("phone"))
    new_name = normalize_text(new_business.get("name"))
    new_address = normalize_text(new_business.get("address"))
    new_website = normalize_text(new_business.get("website"))

    for _, existing in existing_businesses.iterrows():
        existing_phone = normalize_phone(existing.get("phone"))
        existing_name = normalize_text(existing.get("name"))
        existing_address = normalize_text(existing.get("address"))
        existing_website = normalize_text(existing.get("website"))

        # Same phone number
        if new_phone and existing_phone and new_phone == existing_phone:
            return True

        # Same website
        if new_website and existing_website and new_website == existing_website:
            return True

        # Same name and address
        if new_name and new_address and new_name == existing_name and new_address == existing_address:
            return True

    return False
