import re
import time
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

RAW_FILE = Path("data/raw/justdial.csv")

BUSINESS_SELECTOR = (By.CSS_SELECTOR, "div.resultbox_textbox")
NAME_SELECTOR = (By.CSS_SELECTOR, "a.resultbox_title_anchorbox")
RATING_SELECTOR = (By.CSS_SELECTOR, "li.resultbox_totalrate")
REVIEW_SELECTOR = (By.CSS_SELECTOR, "li.resultbox_countrate")
ADDRESS_SELECTOR = (By.CSS_SELECTOR, "div.locatcity")
PHONE_SELECTOR = (By.CSS_SELECTOR, "span.callcontent")

START_URLS = ["https://www.justdial.com/Nagpur/Waterproofing-Contractors/nct-10533854"]

def init_driver():
    """Create Selenium driver and wait."""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    return driver, WebDriverWait(driver, 15)


def extract_business(card):
    """Extract data from one Justdial business card."""
    try:
        name_element = card.find_element(*NAME_SELECTOR)

        name = name_element.get_attribute("aria-label")
        url = name_element.get_attribute("href")

        if url and url.startswith("/"):
            url = f"https://www.justdial.com{url}"

        rating = None
        rating_elements = card.find_elements(*RATING_SELECTOR)

        if rating_elements:
            try:
                rating = float(rating_elements[0].text.strip())
            except ValueError:
                pass

        reviews = 0
        review_elements = card.find_elements(*REVIEW_SELECTOR)

        if review_elements:
            match = re.search(r"\d[\d,]*", review_elements[0].text)
            if match:
                reviews = int(match.group().replace(",", ""))

        address = "Not available"
        address_elements = card.find_elements(*ADDRESS_SELECTOR)

        if address_elements:
            address = address_elements[0].text.strip()

        phone = "Not available"
        phone_elements = card.find_elements(*PHONE_SELECTOR)

        if phone_elements:
            phone = phone_elements[0].text.strip()

        return {
            "name": name,
            "rating": rating,
            "reviews": reviews,
            "address": address,
            "phone": phone,
            "url": url,
            "source": "Justdial",
            "source_url": url
        }

    except Exception as e:
        print(f"Could not extract business: {e}")
        return None


def scrape_justdial_page(driver, wait, url):
    """Scrape businesses from a Justdial category page."""
    driver.get(url)

    wait.until(
        EC.presence_of_element_located(BUSINESS_SELECTOR)
    )

    businesses = {}
    no_change = 0

    while no_change < 3:
        cards = driver.find_elements(*BUSINESS_SELECTOR)
        old_count = len(cards)

        for card in cards:
            data = extract_business(card)

            if data and data["source_url"]:
                businesses[data["source_url"]] = data

        print(f"Businesses found: {len(businesses)}")

        if not cards:
            break

        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});",
            cards[-1]
        )

        try:
            wait.until(
                lambda d: len(
                    d.find_elements(*BUSINESS_SELECTOR)
                ) > old_count
            )
            no_change = 0

        except:
            no_change += 1
            time.sleep(3)

    return businesses


def justdial_scraper_main(urls):
    """Scrape and save raw Justdial businesses."""
    driver, wait = init_driver()
    all_businesses = {}

    try:
        for url in urls:
            print(f"\nScraping: {url}")

            businesses = scrape_justdial_page(
                driver,
                wait,
                url
            )

            all_businesses.update(businesses)

        df = pd.DataFrame(all_businesses.values())

        RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(RAW_FILE, index=False)

        print(f"\nSaved raw data: {RAW_FILE}")
        print(f"Total businesses: {len(df)}")

        return df

    finally:
        input("\nPress Enter to close Chrome...")
        driver.quit()


if __name__ == "__main__":
    justdial_scraper_main(START_URLS)