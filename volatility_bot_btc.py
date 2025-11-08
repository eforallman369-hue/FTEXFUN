import logging
import requests
import time
from telegram.ext import Application, CommandHandler, ContextTypes, JobQueue
from telegram import Update
import os

# --- KONFIGURASI BOT (SUDAH DIISI) ---
# 1. TOKEN BOT ANDA
TOKEN_BOT_TELEGRAM = os.environ.get('TELEGRAM_TOKEN', '8332047376:AAEOZC9xVGfL-sEJ59Yj4hCBFzxTavFBe6E') 

# 2. ID CHAT PRIBADI ANDA (8010782978)
TARGET_CHAT_ID = int(os.environ.get('TARGET_CHAT_ID', '8010782978')) 

# 3. KONFIGURASI BTC
COIN_ID = "bitcoin" 
COIN_SYMBOL = "BTC"
CURRENCY = "usd"

# 4. Ambang Batas Volatilitas (%) dan Interval Cek
VOLATILITY_THRESHOLD = 1.0 # Alert jika BTC bergerak 1.0% dalam 2 menit
CHECK_INTERVAL_SECONDS = 120 # Cek setiap 120 detik (2 menit)

last_price = 0.0 

# Menyiapkan Logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- FUNGSI PENDUKUNG ---
def get_current_price():
    """Mengambil harga BTC saat ini dari CoinGecko (API Gratis)."""
    url = f"https://api.coingecko.com/api/v3/simple/price?ids={COIN_ID}&vs_currencies={CURRENCY}"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        return data.get(COIN_ID, {}).get(CURRENCY, 0.0)
    except Exception as e:
        logging.error(f"Gagal mengambil harga: {e}")
        return 0.0

# --- FUNGSI UTAMA JOB (BERJALAN OTOMATIS) ---
async def check_volatility(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Job yang membandingkan harga BTC saat ini dengan harga sebelumnya."""
    global last_price
    current_price = get_current_price()
    
    if current_price == 0.0: return
    
    # Inisialisasi
    if last_price == 0.0:
        last_price = current_price
        logging.info(f"Inisialisasi harga {COIN_SYMBOL} di ${current_price:,.2f}")
        return

    # Hitung Perubahan Persentase
    price_change = ((current_price - last_price) / last_price) * 100
    alert_needed = False
    
    # --- LOGIKA VOLATILITAS BTC ---
    if abs(price_change) >= VOLATILITY_THRESHOLD:
        tipe_alert = "PUMP/BREAKOUT 📈" if price_change > 0 else "DUMP/BREAKDOWN 📉"
        
        # Buat Notifikasi
        alert_msg = f"⚡️ **VOLATILITY ALERT! {COIN_SYMBOL}**\n"
        alert_msg += f"Tipe: `{tipe_alert}`\n"
        alert_msg += f"Perubahan: `{price_change:.2f}%` dalam {CHECK_INTERVAL_SECONDS} detik.\n"
        alert_msg += f"Harga Saat Ini: **${current_price:,.2f}** {CURRENCY.upper()}"
        alert_needed = True
        
    last_price = current_price

    # Kirim Alert
    if alert_needed:
        await context.bot.send_message(
            chat_id=TARGET_CHAT_ID,
            text=alert_msg,
            parse_mode='Markdown'
        )

# --- FUNGSI TELEGRAM COMMAND & MAIN ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        f"Bot Volatility Alert (IVA) siap. Memantau {COIN_SYMBOL}. Gunakan /monitor untuk memulai."
    )

async def monitor_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    
    current_jobs = context.job_queue.get_jobs_by_name("volatility_monitor")
    if current_jobs:
        await update.message.reply_text(f"Pemantauan sudah berjalan, mengecek setiap {CHECK_INTERVAL_SECONDS} detik.")
        return
        
    context.job_queue.run_repeating(
        callback=check_volatility, 
        interval=CHECK_INTERVAL_SECONDS, 
        first=0, 
        chat_id=TARGET_CHAT_ID, 
        name="volatility_monitor"
    )
    
    await update.message.reply_text(
        f"🚀 **IVA Diaktifkan!**\n"
        f"Memantau **{COIN_SYMBOL.upper()}**.\n"
        f"Ambang Batas Alert: **{VOLATILITY_THRESHOLD}%** dalam {CHECK_INTERVAL_SECONDS} detik.\n"
    )

def main() -> None:
    if not TOKEN_BOT_TELEGRAM or TARGET_CHAT_ID == 8010782978:
         # Pengecekan keamanan: Pastikan token ada (meskipun sudah diisi)
         pass 
         
    application = Application.builder().token(TOKEN_BOT_TELEGRAM).build()
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("monitor", monitor_command))
    
    print("Bot Volatility Alert BTC berjalan.")
    application.run_polling()

if __name__ == "__main__":
    main()