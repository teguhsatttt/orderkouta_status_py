
from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from datetime import datetime
from repo import members

def human_delta(expire_dt: datetime) -> str:
    now = datetime.utcnow()
    delta = expire_dt - now
    if delta.total_seconds() <= 0:
        return "Expired"
    days = delta.days
    hours = delta.seconds // 3600
    minutes = (delta.seconds % 3600) // 60
    return f"{days} hari {hours} jam {minutes} menit"

async def status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    rec = members.load(user_id)
    if not rec:
        await update.effective_chat.send_message("Kamu belum punya paket aktif. Ketik /order untuk mulai.")
        return
    expire_str = rec.get("membership_expire")
    try:
        expire_dt = datetime.fromisoformat(expire_str.replace("Z", ""))
    except Exception:
        await update.effective_chat.send_message("Data paket kamu tidak lengkap.")
        return
    months = rec.get("months")
    await update.effective_chat.send_message(
        f"📦 Paket VIP {months} bulan
"
        f"⏳ Berakhir: {expire_dt.strftime('%a, %d %b %Y %H:%M UTC')}
"
        f"🔑 Sisa masa aktif: {human_delta(expire_dt)}"
    )

def register(app):
    app.add_handler(CommandHandler("status", status_cmd))
