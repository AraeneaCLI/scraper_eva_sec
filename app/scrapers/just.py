import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

def get_text(card, selector):
    try:
        return card.find_element(By.CSS_SELECTOR, selector).text.strip()
    except:
        return ""


def extract_business(card):

    return {
        "name": get_text(card, "span.resultbox_title_anchor"),
        "rating": get_text(card, "li.resultbox_totalrate"),
        "reviews": get_text(card, "li.resultbox_countrate"),
        "address": get_text(card, ".locatcity"),
        "phone": get_text(card, ".callcontent"),
    }

# -----------------------------
# RATE LIMITER
# -----------------------------

REQUEST_INTERVAL = 60 / 8
last_request = 0


def wait_for_rate_limit():
    global last_request

    elapsed = time.monotonic() - last_request

    if elapsed < REQUEST_INTERVAL:
        time.sleep(REQUEST_INTERVAL - elapsed)

    last_request = time.monotonic()


# -----------------------------
# SELENIUM
# -----------------------------

options = Options()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)

try:
    url = "https://www.justdial.com/Nagpur/Waterproofing-Contractors/nct-10533854"

    wait_for_rate_limit()

    print("Opening:", url)

    driver.get(url)

    time.sleep(8)

    print("Title:", driver.title)
    print("Page source:", len(driver.page_source))

    # -----------------------------
    # FIND BUSINESS CARDS
    # -----------------------------

    cards = driver.find_elements(
        By.CSS_SELECTOR,
        "div.resultbox"
    )

    print("Business cards found:", len(cards))

    for card in cards:

        business = extract_business(card)

        print("\n" + "=" * 60)

        for key, value in business.items():
            print(f"{key}: {value}")

    input("\nPress Enter to close...")

finally:
    driver.quit()