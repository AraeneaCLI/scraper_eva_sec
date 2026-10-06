from selenium.webdriver.common.by import By


# Search page
SEARCH_BOX_SELECTOR = (By.NAME, "q")
RESULTS_PANEL_SELECTOR = (By.CSS_SELECTOR, 'div[role="feed"]')

# Business card
BUSINESS_SELECTOR = (By.CLASS_NAME, "hfpxzc")
RATING_SELECTOR = (By.CSS_SELECTOR, "span.MW4etd")
REVIEW_SELECTOR = (By.CSS_SELECTOR, "span.UY7F9")

# Business detail page
ADDRESS_SELECTOR = (By.CSS_SELECTOR, 'button[aria-label^="Address:"]')
PHONE_SELECTOR = (By.CSS_SELECTOR, 'button[aria-label^="Phone:"]')
WEBSITE_SELECTOR = (By.CSS_SELECTOR, 'a[aria-label^="Website:"]')