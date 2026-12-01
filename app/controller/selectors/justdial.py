from selenium.webdriver.common.by import By


BUSINESS_CARD = (By.CSS_SELECTOR, "div.resultbox_textbox")
NAME = (By.CSS_SELECTOR, "a.resultbox_title_anchorbox")
RATING = (By.CSS_SELECTOR, "li.resultbox_totalrate")
REVIEWS = (By.CSS_SELECTOR, "li.resultbox_countrate")
ADDRESS = (By.CSS_SELECTOR, "div.locatcity")
PHONE = (By.CSS_SELECTOR, "span.callcontent")