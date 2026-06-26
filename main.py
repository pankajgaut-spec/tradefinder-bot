import time
import pandas as pd
import pandas_ta as ta
import yfinance as yf
import requests
import warnings
warnings.filterwarnings('ignore')

# --- 100% क्लीन कॉन्फ़िगरेशन वेरिएबल्स ---
FINAL_TOKEN = "8972239145:AAG4h_HyEU3EkMyiYeTXzJz9g871Ua0r1KI"
FINAL_CHAT_ID = "7547016828"

SYMBOLS = {
    "BTC-USD": "Bitcoin",
    "^NSEI": "NIFTY 50",
    "^NSEBANK": "BANKNIFTY"
}

state = {sym: {"ob_count": 0, "os_count": 0} for sym in SYMBOLS}

# --- टेलीग्राम अलर्ट फ़ंक्शन (पूर्ण रूप से नया रूट) ---
def send_telegram_alert(message):
    try:
        # यूआरएल को सीधे बिना किसी मैशअप के स्ट्रिंग जोड़कर बनाया गया है
        api_endpoint = "https://api.telegram.org/bot" + str(FINAL_TOKEN).strip() + "/sendMessage"
        
        payload = {
            "chat_id": str(FINAL_CHAT_ID).strip(),
            "text": message,
            "parse_mode": "Markdown"
        }
        
        # डायरेक्ट नेटवर्क रिक्वेस्ट भेजना
        response = requests.post(api_endpoint, json=payload, timeout=15)
        if response.status_code == 200:
            print(f"[+] Telegram Alert Sent Successfully!")
        else:
            print(f"[-] Telegram API Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[-] Telegram Network Error: {e}")

# --- सिग्नल चेकिंग लॉजिक ---
def check_signals():
    print("\n[+] लाइव बाज़ार डेटा स्कैन किया जा रहा है...")
    for symbol, name in SYMBOLS.items():
        try:
            df = yf.download(tickers=symbol, period="5d", interval="5m", progress=False)
            if df.empty:
                print(f"[-] {name} का डेटा नहीं मिला।")
                continue
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
                
            df.ta.rsi(length=14, append=True)
            rsi_col = [col for col in df.columns if 'RSI' in col]
            if not rsi_col:
                continue
                
            rsi_col_name = rsi_col[0]
            current_rsi = float(df[rsi_col_name].iloc[-1])
            prev_rsi = float(df[rsi_col_name].iloc[-2])
            
            ob_count = state[symbol]["ob_count"]
            os_count = state[symbol]["os_count"]
            
            print(f"🔄 {name} -> Last RSI: {prev_rsi:.2f} | Current RSI: {current_rsi:.2f}")
            
            # --- 1. SELL नियम (70 पार कर नीचे आना) ---
            if prev_rsi > 70 and current_rsi <= 70:
                ob_count += 1
                state[symbol]["ob_count"] = ob_count
                print(f"⚠️ [{name}] RSI 70 के नीचे आया. काउंट: {ob_count}/3")
                if ob_count >= 3:
                    msg = f"🚨 *SELL SIGNAL: {name}*\n📈 RSI 3 बार Overbought ज़ोन से नीचे आया है!\n📊 Current RSI: {current_rsi:.2f}"
                    send_telegram_alert(msg)
                    state[symbol]["ob_count"] = 0 
            
            # --- 2. BUY नियम (30 पार कर ऊपर आना) ---
            elif prev_rsi < 30 and current_rsi >= 30:
                os_count += 1
                state[symbol]["os_count"] = os_count
                print(f"⚠️ [{name}] RSI 30 के ऊपर आया. काउंट: {os_count}/3")
                if os_count >= 3:
                    msg = f"🚨 *BUY SIGNAL: {name}*\n📉 RSI 3 बार Oversold ज़ोन से ऊपर आया है!\n📊 Current RSI: {current_rsi:.2f}"
                    send_telegram_alert(msg)
                    state[symbol]["os_count"] = 0 
                    
            if current_rsi > 55: state[symbol]["os_count"] = 0
            if current_rsi < 45: state[symbol]["ob_count"] = 0
                
        except Exception as e:
            print(f"Error processing {name}: {e}")

if __name__ == "__main__":
    print("[*] नया फ्रेश ट्रेडिंग बॉट शुरू हो गया है...")
    start_msg = "🚀 *Trading Bot Started Successfully!*\n📊 BTC, NIFTY, और BANKNIFTY की लाइव निगरानी शुरू हो गई है।"
    send_telegram_alert(start_msg)
    
    while True:
        check_signals()
        time.sleep(300)
