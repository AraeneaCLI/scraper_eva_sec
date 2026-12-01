from selenium.webdriver.common.by import By


# Search page
SEARCH_BOX_SELECTOR = (By.NAME, "q")
RESULTS_PANEL_SELECTOR = (By.CSS_SELECTOR, 'div[role="feed"]')

# Business card
BUSINESS_SELECTOR = (By.CLASS_NAME, "hfpxzc")
RATING_SELECTOR = (By.CSS_SELECTOR, "span.Y0A0hc")
REVIEW_SELECTOR = (By.CSS_SELECTOR, "span.hE1fue")

# Business detail page
ADDRESS_SELECTOR = (By.CSS_SELECTOR, 'button[aria-label^="Address:"]')
PHONE_SELECTOR = (By.CSS_SELECTOR, 'button[aria-label^="Phone:"]')
WEBSITE_SELECTOR = (By.CSS_SELECTOR, 'a[aria-label^="Website:"]')
