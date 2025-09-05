import undetected_chromedriver as uc
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
import time
from bs4 import BeautifulSoup
from flask import Flask, jsonify
from flask_cors import CORS
import urllib.parse

# This helper function scrapes a page that is already loaded.
def scrape_alza_page(driver, model_name):
    try:
        wait = WebDriverWait(driver, 15)
        
        # Click filters and sort
        try:
            wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "label[for='inpStatusNew']"))).click()
            print(f"[{model_name}] Clicked 'Nové' filter.")
            time.sleep(2)
        except TimeoutException:
            print(f"[{model_name}] Could not find 'Nové' filter.")
            
        try:
            wait.until(EC.element_to_be_clickable((By.XPATH, "//*[normalize-space()='Skladem kdekoliv']"))).click()
            print(f"[{model_name}] Clicked 'Skladem kdekoliv' filter.")
            time.sleep(3)
        except TimeoutException:
            print(f"[{model_name}] Could not find 'Skladem kdekoliv' filter.")
            
        try:
            wait.until(EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), 'Nejlevnější')]"))).click()
            print(f"[{model_name}] Sorted by cheapest.")
            time.sleep(3)
        except TimeoutException:
            print(f"[{model_name}] Could not find 'Nejlevnější' sort button.")

        # Wait for products to be visible
        try:
            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#boxes .browsingitem")))
            print(f"[{model_name}] Products are visible.")
        except TimeoutException:
            print(f"[{model_name}] Products did not render in time.")
            return None

        html_content = driver.page_source
        soup = BeautifulSoup(html_content, 'html.parser')
        first_box = soup.select_one("#boxes div.browsingitem")
        if first_box:
            price_element = first_box.select_one(".price-box__primary-price__value")
            link_element = first_box.select_one("a.browsinglink")
            if price_element and link_element:
                price_text = price_element.get_text(strip=True)
                price_clean = price_text.replace('\xa0', '').replace(',', '.').replace(' ', '').strip(' -').strip('Kč')
                product_price = int(float(price_clean))
                product_link = "https://www.alza.cz" + link_element['href']
                print(f"[{model_name}] SUCCESS! Found cheapest item. Price: {product_price}")
                return {"price": product_price, "link": product_link}
        print(f"[{model_name}] Could not find any in-stock items after filtering.")
        return None
    except Exception as e:
        print(f"An error occurred while scraping the page for {model_name}: {e}")
        return None

# --- Flask App ---
app = Flask(__name__)
CORS(app)
gpus_to_track = [
    # { "model": "NVIDIA RTX 5090", "performance": 152 },
    # { "model": "NVIDIA RTX 5080", "performance": 100 },
    # { "model": "AMD RX 7900 XTX", "performance": 88 },
    # { "model": "NVIDIA RTX 5070 Ti", "performance": 87 },
    # { "model": "AMD RX 9070 XT", "performance": 83 },
    # { "model": "AMD RX 7900 XT", "performance": 76 },
    { "model": "AMD RX 9070", "performance": 75 },
    { "model": "NVIDIA RTX 5070", "performance": 68 }
]
@app.route('/api/gpus')
def get_gpus():
    scraped_gpus = []
    
    options = webdriver.chrome.options.Options()
    options.add_argument("--disable-blink-features=AutomationControlled")
    # options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    
    driver = None
    try:
        print("--- Initializing single browser session ---")
        driver = uc.Chrome(options=options)
        
        # Perform a "warm-up" navigation on the same domain
        print("--- Warming up session on Alza.cz ---")
        driver.get("https://www.alza.cz")
        time.sleep(2)

        for gpu in gpus_to_track:
            model = gpu["model"]
            print(f"--- Starting scrape for '{model}' ---")
            
            query = urllib.parse.quote(model)
            url = f"https://www.alza.cz/search.htm?exps={query}"
            
            driver.get(url)
            time.sleep(2) # Give page a moment to load
            
            # Since the session is warm, Cloudflare is less likely.
            # We handle the cookie banner if it appears on the search page.
            try:
                button = WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.XPATH, "//*[normalize-space()='Rozumím']")))
                driver.execute_script("arguments[0].click();", button)
                WebDriverWait(driver, 3).until(EC.invisibility_of_element_located((By.CLASS_NAME, "cookies-info")))
            except TimeoutException:
                pass # No cookie banner, continue
            
            result = scrape_alza_page(driver, model)
            
            scraped_gpus.append({
                "model": model,
                "performance": gpu['performance'],
                "price": result["price"] if result else None,
                "link": result["link"] if result else f"https://www.alza.cz/search.htm?exps={urllib.parse.quote(model)}"
            })
        
        return jsonify(scraped_gpus)

    except Exception as e:
        print(f"A fatal error occurred in the main app route: {e}")
        if driver:
            driver.save_screenshot("fatal_error_main_app.png")
        return jsonify({"error": "A fatal error occurred during scraping."}), 500
    finally:
        if driver:
            print("--- Closing browser session ---")
            driver.quit()

if __name__ == '__main__':
    app.run(debug=True)