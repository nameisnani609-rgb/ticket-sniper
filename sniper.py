import time
import threading
import requests
from flask import Flask
from supabase import create_client, Client
from playwright.sync_api import sync_playwright

# --- 1. PASTE YOUR KEYS HERE ---
SUPABASE_URL = "https://fcjfdgscufnunhqcacij.supabase.co/rest/v1/"
SUPABASE_KEY = "sb_publishable_0P6_lFChZWjTtlV6Xg39Ig_MncvB4sZ"
TELEGRAM_TOKEN = "8600762494:AAEhHr4VQpAwPUKzTfi0_RwBx0u_ypisma8"
TELEGRAM_CHAT_ID = "7416031746"
# --- 2. SETUP CONNECTIONS ---
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
app = Flask(__name__)

# This is the webpage UptimeRobot will ping to keep the script awake
@app.route('/')
def keep_alive():
    return "🟢 Ticket Sniper is Awake and Hunting!"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    requests.post(url, json=payload)
    print("🚨 Telegram Alert Sent!")

# --- 3. THE CONTINUOUS LOOP ---
def run_sniper_loop():
    print("Starting the continuous monitor loop...")
    
    # We open Playwright once and keep it open in the background
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        target_url = "https://in.bookmyshow.com/explore/movies" # Change to a specific movie URL to test
        
        while True:
            try:
                print(f"[{time.strftime('%H:%M:%S')}] Checking {target_url}...")
                page.goto(target_url, timeout=60000)
                time.sleep(5) 
                
                book_button = page.locator("text=Book Tickets").first
                
                if book_button.is_visible():
                    print("🎟️ TICKETS ARE LIVE!")
                    send_telegram_alert(f"🚨 TICKETS ARE LIVE! Book here: {target_url}")
                    # Sleep for a long time after finding it so it doesn't spam your phone
                    time.sleep(3600) 
                else:
                    print("Not live yet. Sleeping for 2 minutes...")
                    
            except Exception as e:
                print(f"Error during check: {e}")
            
            # Wait 120 seconds (2 minutes) before checking again
            time.sleep(120)

# --- 4. START EVERYTHING ---
if __name__ == "__main__":
    # 1. Start the scraping loop in a background thread
    monitor_thread = threading.Thread(target=run_sniper_loop, daemon=True)
    monitor_thread.start()
    
    # 2. Start the web server on the main thread (Port 10000 is standard for Render)
    app.run(host='0.0.0.0', port=10000)