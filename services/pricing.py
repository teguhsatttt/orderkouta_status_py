
from services.uniq import next_code
def clamp(m): return max(1, min(12, int(m)))
def subtotal(price_per_month, months):
    months = clamp(months); return price_per_month*months
def amount(price_per_month, months):
    months = clamp(months); return price_per_month*months + next_code()  # 2 digit unik 1..99 rotate
def order_ref(user_id, months): return f"ORD-{user_id}-{months}m"
