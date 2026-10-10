from selenium.webdriver.common.by import By

# Search page
# Using ID is much more stable than name="q"
SEARCH_BOX_SELECTOR = (By.ID, "searchboxinput")
RESULTS_PANEL_SELECTOR = (By.CSS_SELECTOR, 'div[role="feed"]')

# Business card (List items)
# Replaces obfuscated class "hfpxzc". Every business card has a link with this URL pattern.
BUSINESS_SELECTOR = (By.CSS_SELECTOR, 'div[role="feed"] a[href*="/maps/place/"]')

# Rating & Reviews
# Replaces "MW4etd" and "UY7F9". Targets the accessibility label container, 
# then grabs the specific hidden text spans inside it.
RATING_SELECTOR = (By.XPATH, './/span[contains(@aria-label, "stars")]/span[@aria-hidden="true"][1]')
REVIEW_SELECTOR = (By.XPATH, './/span[contains(@aria-label, "stars")]/span[contains(text(), "(") or contains(text(), ",")]')

# Business detail page
# Using 'data-item-id' makes your scraper language-agnostic. 
# If Maps accidentally loads in a different language, 'aria-label="Address:"' fails, but 'data-item-id' survives.
ADDRESS_SELECTOR = (By.CSS_SELECTOR, '[data-item-id="address"]')
PHONE_SELECTOR = (By.CSS_SELECTOR, '[data-item-id^="phone:"]')
WEBSITE_SELECTOR = (By.CSS_SELECTOR, '[data-item-id="authority"]')