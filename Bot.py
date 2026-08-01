import json
import os
from datetime import datetime, timedelta
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# ===== تنظیمات =====
TOKEN = "توکن_ربات_اینجا"  # توکنی که از BotFather گرفتی
DATA_FILE = "data.json"

# ===== وضعیت‌های مکالمه =====
REGION, TYPE, METER, PRICE, DESC, CUSTOMER_NAME, CUSTOMER_WANT = range(7)

# ===== ذخیره و بارگذاری داده‌ها =====
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"properties": [], "customers": []}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ===== منوی اصلی =====
def main_menu():
    return ReplyKeyboardMarkup([
        ["🏠 ثبت ملک", "🔍 جستجوی ملک"],
        ["👤 ثبت مشتری", "📋 لیست مشتری‌ها"],
        ["⏰ یادآوری پیگیری", "📋 لیست ملک‌ها"]
    ], resize_keyboard=True)

# ===== دستور شروع =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! به ربات مشاور املاک خوش اومدی 🏠\nاز منوی زیر انتخاب کن:",
        reply_markup=main_menu()
    )

# ===== ثبت ملک =====
async def add_property_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("منطقه ملک رو بنویس (مثلاً: سعادت‌آباد):")
    return REGION

async def add_property_region(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["region"] = update.message.text
    await update.message.reply_text("نوع ملک چیه؟ (آپارتمان، ویلا، زمین، مغازه)")
    return TYPE

async def add_property_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["type"] = update.message.text
    await update.message.reply_text("متراژ رو بنویس (مثلاً: ۱۲۰):")
    return METER

async def add_property_meter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["meter"] = update.message.text
    await update.message.reply_text("قیمت رو بنویس (به تومان):")
    return PRICE

async def add_property_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["price"] = update.message.text
    await update.message.reply_text("توضیحات ملک رو بنویس (یا /skip برای رد کردن):")
    return DESC

async def add_property_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text == "/skip":
        context.user_data["desc"] = "—"
    else:
        context.user_data["desc"] = update.message.text

    data = load_data()
    prop = {
        "region": context.user_data["region"],
        "type": context.user_data["type"],
        "meter": context.user_data["meter"],
        "price": context.user_data["price"],
        "desc": context.user_data["desc"],
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    data["properties"].append(prop)
    save_data(data)

    await update.message.reply_text(
        f"✅ ملک ثبت شد!\nمنطقه: {prop['region']}\nنوع: {prop['type']}\nمتراژ: {prop['meter']}\nقیمت: {prop['price']} تومان\nتوضیحات: {prop['desc']}",
        reply_markup=main_menu()
    )
    return ConversationHandler.END

# ===== جستجوی ملک =====
async def search_property(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("منطقه یا نوع ملک رو بنویس تا جستجو کنم:")
    return 1

async def search_property_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.lower()
    data = load_data()
    results = [p for p in data["properties"] if query in p["region"].lower() or query in p["type"].lower()]

    if not results:
        await update.message.reply_text("❌ ملکی با این مشخصات پیدا نشد.", reply_markup=main_menu())
    else:
        msg = "🔍 نتایج جستجو:\n\n"
        for i, p in enumerate(results, 1):
            msg += f"{i}. {p['region']} | {p['type']} | {p['meter']}م | {p['price']} تومان\n"
        await update.message.reply_text(msg, reply_markup=main_menu())
    return ConversationHandler.END

# ===== ثبت مشتری =====
async def add_customer_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("اسم مشتری رو بنویس:")
    return CUSTOMER_NAME

async def add_customer_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["cname"] = update.message.text
    await update.message.reply_text("خواسته‌هاش چیه؟ (منطقه، بودجه، نوع ملک...)")
    return CUSTOMER_WANT

async def add_customer_want(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    customer = {
        "name": context.user_data["cname"],
        "want": update.message.text,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "follow_up": (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
    }
    data["customers"].append(customer)
    save_data(data)

    await update.message.reply_text(
        f"✅ مشتری ثبت شد!\nاسم: {customer['name']}\nخواسته: {customer['want']}\nیادآوری پیگیری: {customer['follow_up']}",
        reply_markup=main_menu()
    )
    return ConversationHandler.END

# ===== لیست مشتری‌ها =====
async def list_customers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["customers"]:
        await update.message.reply_text("هنوز مشتری‌ای ثبت نشده.", reply_markup=main_menu())
        return
    msg = "👤 لیست مشتری‌ها:\n\n"
    for i, c in enumerate(data["customers"], 1):
        msg += f"{i}. {c['name']} — {c['want']} (پیگیری: {c['follow_up']})\n"
    await update.message.reply_text(msg, reply_markup=main_menu())

# ===== لیست ملک‌ها =====
async def list_properties(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["properties"]:
        await update.message.reply_text("هنوز ملکی ثبت نشده.", reply_markup=main_menu())
        return
    msg = "🏠 لیست ملک‌ها:\n\n"
    for i, p in enumerate(data["properties"], 1):
        msg += f"{i}. {p['region']} | {p['type']} | {p['meter']}م | {p['price']} تومان\n"
    await update.message.reply_text(msg, reply_markup=main_menu())

# ===== یادآوری پیگیری =====
async def follow_up(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    today = datetime.now().strftime("%Y-%m-%d")
    due = [c for c in data["customers"] if c["follow_up"] <= today]

    if not due:
        await update.message.reply_text("⏰ مشتری‌ای برای پیگیری امروز نیست.", reply_markup=main_menu())
        return
    msg = "⏰ مشتری‌هایی که باید پیگیری کنی:\n\n"
    for c in due:
        msg += f"👤 {c['name']} — {c['want']}\n"
    await update.message.reply_text(msg, reply_markup=main_menu())

# ===== راه‌اندازی =====
def main():
    app = Application.builder().token(TOKEN).build()

    # ثبت ملک
    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Text("🏠 ثبت ملک"), add_property_start)],
        states={
            REGION: [MessageHandler(filters.TEXT, add_property_region)],
            TYPE: [MessageHandler(filters.TEXT, add_property_type)],
            METER: [MessageHandler(filters.TEXT, add_property_meter)],
            PRICE: [MessageHandler(filters.TEXT, add_property_price)],
            DESC: [MessageHandler(filters.TEXT, add_property_desc)],
        },
        fallbacks=[]
    ))

    # جستجوی ملک
    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Text("🔍 جستجوی ملک"), search_property)],
        states={1: [MessageHandler(filters.TEXT, search_property_result)]},
        fallbacks=[]
    ))

    # ثبت مشتری
    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Text("👤 ثبت مشتری"), add_customer_start)],
        states={
            CUSTOMER_NAME: [MessageHandler(filters.TEXT, add_customer_name)],
            CUSTOMER_WANT: [MessageHandler(filters.TEXT, add_customer_want)],
        },
        fallbacks=[]
    ))

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Text("📋 لیست مشتری‌ها"), list_customers))
    app.add_handler(MessageHandler(filters.Text("📋 لیست ملک‌ها"), list_properties))
    app.add_handler(MessageHandler(filters.Text("⏰ یادآوری پیگیری"), follow_up))

    app.run_polling()

if __name__ == "__main__":
    main()
