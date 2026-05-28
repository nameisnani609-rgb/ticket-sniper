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

@app.route('/')
def keep_alive():
    return "🟢 Ticket Sniper is Awake and Hunting Database Targets!"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    requests.post(url, json=payload)
    print("🚨 Telegram Alert Sent!")

def get_active_movies():
    """Fetches all movies from Supabase where monitoring_active is True"""
    try:
        response = supabase.table("Movies").select("title, bms_url").eq("monitoring_active", True).execute()
        return response.data
    except Exception as e:
        print(f"Database error: {e}")
        return []

# --- 3. THE CONTINUOUS LOOP ---
def run_sniper_loop():
    print("Starting the database-driven monitor loop...")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        while True:
            # 1. Pull the fresh list of targets from your database
            active_targets = get_active_movies()
            
            if not active_targets:
                print(f"[{time.strftime('%H:%M:%S')}] No active movies in database. Sleeping...")
            
            # 2. Loop through every active movie and check it
            for movie in active_targets:
                title = movie.get("title")
                target_url = movie.get("bms_url")
                
                try:
                    print(f"[{time.strftime('%H:%M:%S')}] Checking {title} at {target_url}...")
                    page.goto(target_url, timeout=60000)
                    time.sleep(5) 
                    
                    book_button = page.locator("text=Book Tickets").first
                    
                    if book_button.is_visible():
                        print(f"🎟️ {title} TICKETS ARE LIVE!")
                        send_telegram_alert(f"🚨 {title} TICKETS ARE LIVE! Book here: {target_url}")
                        
                        # Automatically turn off monitoring in the database so it doesn't spam you
                        supabase.table("Movies").update({"monitoring_active": False}).eq("bms_url", target_url).execute()
                        print(f"Disabled monitoring for {title} in database.")
                    else:
                        print(f"Not live yet for {title}.")
                        
                except Exception as e:
                    print(f"Error during check for {title}: {e}")
            
            # Wait 120 seconds before checking the database and URLs again
            time.sleep(120)

# --- 4. START EVERYTHING ---
if __name__ == "__main__":
    monitor_thread = threading.Thread(target=run_sniper_loop, daemon=True)
    monitor_thread.start()
    app.run(host='0.0.0.0', port=10000)
