import os
import re
import time
from urllib.parse import urljoin, urlparse, urldefrag
from dotenv import load_dotenv

from bs4 import BeautifulSoup
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from supabase import create_client, Client

# --- IMPORTS FOR UBUNTU VM / UNDETECTED CHROMEDRIVER ---
import undetected_chromedriver as uc
from pyvirtualdisplay import Display

# --- 1. SETUP SUPABASE ---
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in environment variables. Make sure your .env file is set up.")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

SOCIAL_DOMAINS = {
    "linkedin.com",
    "instagram.com",
    "facebook.com",
    "twitter.com",
    "x.com",
    "youtube.com",
}


def init_headless_driver():
    """Initializes and returns the Selenium WebDriver using undetected-chromedriver for Linux VM."""
    options = uc.ChromeOptions()
    
    # Do NOT use the native --headless flag. The virtual display handles hiding the browser.
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    
    # Provide the exact path to Google Chrome on Ubuntu
    CHROME_PATH = "/usr/bin/google-chrome"
    
    # Initialize undetected_chromedriver with the path
    driver = uc.Chrome(
        options=options,
        browser_executable_path=CHROME_PATH
    )
    
    driver.set_page_load_timeout(30)
    driver.set_script_timeout(15)
    
    return driver


def load_rendered_page(driver, url):
    """Load a page and wait for its document to become ready."""
    driver.get(url)

    WebDriverWait(driver, 15).until(
        lambda d: d.execute_script(
            "return document.readyState"
        ) in ("interactive", "complete")
    )

    return driver.page_source


def extract_rendered_contacts(html, page_url):
    """Extract emails, phone numbers, and social links."""
    soup = BeautifulSoup(html, "html.parser")

    emails = set()
    phones = set()
    socials = set()

    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        parsed = urlparse(href)

        if parsed.scheme.lower() == "mailto":
            email = parsed.path.split("?")[0].strip().lower()

            if re.fullmatch(
                r"[\w.+-]+@(?:[\w-]+\.)+[a-z]{2,}",
                email,
                re.IGNORECASE,
            ):
                emails.add(email)

        elif parsed.scheme.lower() == "tel":
            phone = parsed.path.strip()

            if phone:
                phones.add(phone)

        elif parsed.scheme.lower() in ("http", "https"):
            absolute_url = urldefrag(
                urljoin(page_url, href)
            ).url

            host = (urlparse(absolute_url).hostname or "").lower()

            # Match actual social-media domains
            if any(
                host == domain or host.endswith("." + domain)
                for domain in SOCIAL_DOMAINS
            ):
                socials.add(absolute_url)

    # Extract contact details also displayed as page text.
    text = soup.get_text(" ", strip=True)

    emails.update(
        email.lower()
        for email in re.findall(
            r"[\w.+-]+@(?:[\w-]+\.)+[a-z]{2,}",
            text,
            re.IGNORECASE,
        )
    )

    phones.update(
        re.findall(
            r"(?<!\w)(?:\+\d{1,3}[\s().-]*)?"
            r"(?:\d[\s().-]*){7,15}\d(?!\w)",
            text,
        )
    )

    return {
        "emails": sorted(emails),
        "phone_numbers": sorted(phones),
        "social_urls": sorted(socials),
    }


def scrape_website_contacts(website):
    """Scrape contact information from a website's rendered page."""
    driver = init_headless_driver()

    try:
        html = load_rendered_page(driver, website)
        final_url = driver.current_url

        result = extract_rendered_contacts(html, final_url)

        # Scroll to trigger some lazy-loaded content.
        driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight)"
        )
        time.sleep(1)

        updated_html = driver.page_source
        extra = extract_rendered_contacts(
            updated_html, driver.current_url
        )

        result["emails"] = sorted(
            set(result["emails"]) | set(extra["emails"])
        )
        result["phone_numbers"] = sorted(
            set(result["phone_numbers"])
            | set(extra["phone_numbers"])
        )
        result["social_urls"] = sorted(
            set(result["social_urls"])
            | set(extra["social_urls"])
        )

        return result

    finally:
        driver.quit()


def process_businesses_from_supabase():
    """Fetches businesses from Supabase, scrapes their sites, and updates the database."""
    
    # 1. Start the Virtual Display for the Ubuntu VM before any Chrome instance opens
    print("Starting Virtual Display for Ubuntu VM...")
    display = Display(visible=0, size=(1920, 1080))
    display.start()
    
    try:
        print("Fetching businesses with websites from Supabase...")
        try:
            # We select the scraped columns so we can check if they are populated
            response = supabase.table('businesses') \
                .select('id, name, website, scraped_emails, scraped_phones, social_urls') \
                .execute()
                
            businesses = response.data
            
            # Safely filter out None/null, empty strings, and 'Not available'
            valid_businesses = [
                b for b in businesses 
                if b.get('website') is not None 
                and str(b.get('website')).strip().lower() not in ['not available', '', 'null']
            ]
            
            print(f"Found {len(valid_businesses)} valid websites to process.\n")
            
        except Exception as e:
            print(f"❌ Failed to fetch from Supabase: {e}")
            return

        for index, business in enumerate(valid_businesses, start=1):
            
            # Retrieve the lists from Supabase (falling back to [] if None)
            emails = business.get('scraped_emails') or []
            phones = business.get('scraped_phones') or []
            socials = business.get('social_urls') or []
            
            # SKIP LOGIC: If the database has anything inside these arrays (including our "NONE" placeholder), skip it.
            if len(emails) > 0 or len(phones) > 0 or len(socials) > 0:
                print(f"[{index}/{len(valid_businesses)}] Skipping: {business['name']} (Already scraped)")
                continue

            website = str(business['website']).strip()
            
            # Ensure URL has a scheme
            if not urlparse(website).scheme:
                website = "https://" + website
                
            print(f"[{index}/{len(valid_businesses)}] Scraping: {business['name']} ({website})")
            
            try:
                # 1. Scrape the contacts
                contacts = scrape_website_contacts(website)
                
                # 2. Update the Supabase record
                # FALLBACK LOGIC: If we find 0 contacts, we push ["NONE"] so it isn't an empty `[]`
                update_data = {
                    "scraped_emails": contacts["emails"] if contacts["emails"] else ["NONE"],
                    "scraped_phones": contacts["phone_numbers"] if contacts["phone_numbers"] else ["NONE"],
                    "social_urls": contacts["social_urls"] if contacts["social_urls"] else ["NONE"]
                }
                
                supabase.table('businesses').update(update_data).eq('id', business['id']).execute()
                
                print(f"  ✅ Database updated!")
                print(f"  -> Emails: {len(contacts['emails'])} | Phones: {len(contacts['phone_numbers'])} | Socials: {len(contacts['social_urls'])}\n")
                
            except TimeoutException:
                print(f"  ⚠️ Error: The website took too long to load. Skipping.\n")
                
                # If a site times out permanently, we can mark it as NONE so we don't hang on it every time
                error_data = {"scraped_emails": ["NONE"], "scraped_phones": ["NONE"], "social_urls": ["NONE"]}
                supabase.table('businesses').update(error_data).eq('id', business['id']).execute()
                
            except Exception as exc:
                print(f"  ❌ Scraping failed: {type(exc).__name__}: {exc}\n")
                
            time.sleep(3)
            
    finally:
        print("Stopping Virtual Display...")
        display.stop()

if __name__ == "__main__":
    process_businesses_from_supabase()
    print("--- Finished processing all businesses! ---")