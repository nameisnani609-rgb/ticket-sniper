import time
import threading
import requests
from flask import Flask, request, render_template_string
from supabase import create_client, Client
from playwright.sync_api import sync_playwright

# --- 1. PASTE YOUR KEYS HERE ---
SUPABASE_URL = "https://fcjfdgscufnunhqcacij.supabase.co"
SUPABASE_KEY = "sb_publishable_0P6_lFChZWjTtlV6Xg39Ig_MncvB4sZ"
TELEGRAM_TOKEN = "8600762494:AAEhHr4VQpAwPUKzTfi0_RwBx0u_ypisma8"
TELEGRAM_CHAT_ID = "7416031746"
# --- 2. SETUP CONNECTIONS ---
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
app = Flask(__name__)

# --- 3. THE WEB DASHBOARD ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Ticket Sniper Control</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background-color: #f4f4f9; padding: 20px; color: #333; }
        .container { max-width: 500px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        h2 { text-align: center; color: #111; }
        label { font-weight: bold; margin-top: 10px; display: block; }
        input[type="text"], input[type="url"] { width: 100%; padding: 10px; margin: 10px 0 20px 0; border: 1px solid #ccc; border-radius: 5px; box-sizing: border-box; }
        button { width: 100%; padding: 12px; background-color: #28a745; color: white; border: none; border-radius: 5px; font-size: 16px; cursor: pointer; font-weight: bold; }
        button:hover { background-color: #218838; }
        .message { text-align: center; font-weight: bold; margin-bottom: 20px; }
        .success { color: #28a745; }
        .error { color: #dc3545; }
    </style>
</head>
<body>
    <div class="container">
        <h2>🎯 Ticket Sniper</h2>
        
        {% if message %}
            <div class="message {{ msg_class }}">{{ message }}</div>
        {% endif %}

        <form method="POST">
            <label>Movie Title</label>
            <input type="text" name="title" placeholder="e.g., Pushpa 2: The Rule" required>
            
            <label>BookMyShow URL</label>
            <input type="url" name="url" placeholder="Paste full link here..." required>
            
            <button type="submit">Add Target & Start Hunting</button>
        </form>
    </div>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def dashboard():
    message = ""
    msg_class = ""
    
    if request.method == 'POST':
        title = request.form.get('title')
        url = request.form.get('url')
        
        try:
            # Insert into database directly from the web form
            supabase.table("movies").insert({
                "title": title, 
                "bms_url": url, 
                "monitoring_active": True
            }).execute()
            message = f"✅ Target Locked: {title}"
            msg_class = "success"
        except Exception as e:
            message = f"❌ Error: Could not save to database."
            msg_class = "error"
            print(f"DB Error: {e}")

    return render_template_string(HTML_TEMPLATE, message=message, msg_class=msg_class)

# --- 4. ALERTS & DATABASE FETCHER ---
def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    requests.post(url, json=payload)
    print("🚨 Telegram Alert Sent!")

def get_active_movies():
    try:
        response = supabase.table("movies").select("title, bms_url").eq("monitoring_active", True).execute()
        return response.data
    except Exception as e:
        print(f"Database error: {e}")
        return []

# --- 5. THE CONTINUOUS LOOP ---
def run_sniper_loop():
    print("Starting the database-driven monitor loop...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        while True:
            active_targets = get_active_movies()
            if not active_targets:
                print(f"[{time.strftime('%H:%M:%S')}] No active movies in database. Sleeping...")
            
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
                        send_telegram_alert(f"🚨 TICKETS ARE LIVE! \nMovie: {title} \nBook here: {target_url}")
                        supabase.table("movies").update({"monitoring_active": False}).eq("bms_url", target_url).execute()
                    else:
                        print(f"Not live yet for {title}.")
                except Exception as e:
                    print(f"Error during check for {title}: {e}")
            
            time.sleep(120)

# --- 6. START EVERYTHING ---
if __name__ == "__main__":
    monitor_thread = threading.Thread(target=run_sniper_loop, daemon=True)
    monitor_thread.start()
    app.run(host='0.0.0.0', port=10000)
