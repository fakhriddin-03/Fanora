import os, json, math, sqlite3, threading
from flask import Flask, jsonify
from telebot import TeleBot, types

BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN yo'q! Render -> Environment Variables ga qo'shing.")
bot = TeleBot(BOT_TOKEN)
GROUP_ID = int(os.environ.get("GROUP_ID", "-5534735390"))
SHOP_LAT = float(os.environ.get("SHOP_LAT", "38.8606"))
SHOP_LON = float(os.environ.get("SHOP_LON", "65.7891"))
SHOP_URL = "https://fakhriddin-03.github.io/Fanora/"

app = Flask(__name__)

@app.route("/")
def health():
    return jsonify({"status": "ok"}), 200

@app.route("/ping")
def ping():
    return "pong", 200

DB = os.environ.get("DB_PATH", "fanora.db")

def db(q, p=()):
    c = sqlite3.connect(DB)
    with c:
        r = c.execute(q, p).fetchone()
    c.close()
    return r

def db_insert(q, p=()):
    c = sqlite3.connect(DB)
    with c:
        rid = c.execute(q, p).lastrowid
    c.close()
    return rid

db("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, lang TEXT, phone TEXT)")
db("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT)")

menu = {
    "national": {"Osh": 35000, "Uyg'urcha Lag'mon Katta": 32000, "Qovurma Lag'mon": 32000,
                 "Qaynatma Sho'rva": 25000, "Teftil": 20000, "Mazza Tushenka": 31000, "Non": 5000},
    "fastfood": {"Shaurma (Kichik)": 15000, "Shaurma (O'rta)": 24000, "Shaurma (Katta)": 32000,
                 "Lavash 50 sm": 25000, "Hot Dog": 10000, "Hot Dog (Katta)": 13000, "Hot Dog Baget": 15000},
    "shashlik": {"Tovuq Qanotchalari 4X": 25000, "Napoleon Shashlik": 17500, "Kuskavoy Shashlik": 18500,
                 "G'ijduvon Shashlik": 17500, "G'ijduvon 2X": 28000, "Jiz (Qo'y go'shti)": 270000,
                 "Jiz (Mol go'shti)": 170000, "Tovuq Tabaka": 37000},
    "drinks": {"Cola 0,5L": 9000, "Cola 1L": 12000, "Cola 1,5L": 18000, "Pepsi 0,5L": 9000,
               "Pepsi 1L": 12000, "Pepsi 1,5L": 18000, "Fanta 0,5L": 9000, "Fanta 1L": 12000,
               "Fanta 1,5L": 18000, "Choy": 5000, "Kofe": 5000},
    "salad": {"Sezar": 38000, "Yaponcha salat": 35000, "Mujskoy Kapriz": 35000, "Majnuntol": 35000,
              "Afina": 35000, "Damskiy Kapriz": 36000, "Olivye": 27000, "Podvoduchka": 27000,
              "Dexqoncha": 19000, "Svejiy": 15000},
}
prices = {}
for c in menu.values():
    prices.update(c)

def norm(items):
    out = {}
    for k, v in items.items():
        if isinstance(v, dict):
            q = v.get("count") or v.get("qty") or v.get("n") or v.get("q") or v.get("son") or 1
        else:
            try:
                q = int(v)
            except (ValueError, TypeError):
                q = 1
        out[k] = q
    return out

def extract(raw):
    if isinstance(raw, dict) and "items" in raw:
        raw = raw["items"]
    if isinstance(raw, list):
        out = {}
        for it in raw:
            if isinstance(it, dict):
                name = it.get("name") or it.get("title") or it.get("id")
                qty = it.get("qty") or it.get("count") or it.get("n") or it.get("q") or 1
                if name:
                    out[name] = out.get(name, 0) + int(qty)
        return out
    if isinstance(raw, dict):
        return norm(raw)
    return {}

T = {
    "uz": {
        "hello": "Xush kelibsiz! 👋", "enter": "🛍 Menuga kirish",
        "ch_phone": "📱 Raqamni o'zgartirish", "ch_lang": "🌐 Tilni o'zgartirish",
        "ask1": "📱 Telefon raqamingizni yuboring (Telegram raqami).", "share": "📱 Raqamni yuborish",
        "ask2": "Raqamingiz: {p}\nAgar shu raqam bo'lsa — yana «Yuborish»ni bosing. Agar boshqa raqam bo'lsa — qo'lda yozing.",
        "saved": "Raqam saqlandi ✅", "ask_loc": "📍 Manzilingizni yuboring (lokatsiya).",
        "loc_btn": "📍 Lokatsiya yuborish",
        "too_far": "😔 Sizning hududingizga yetkazib berish mavjud emas (10 km dan uzoq).",
        "ask_com": "🏠 Qo'shimcha ma'lumot yozing (masalan: «original do'kon yonida») yoki /skip.",
        "sum": "🧾 Buyurtma ma'lumotlari:", "foods": "Taomlar", "deliv": "Yetkazib berish",
        "jami": "JAMI", "q": "Tasdiqlaysizmi?", "yes": "✅ Tasdiqlash", "no": "❌ Bekor qilish",
        "ok": "✅ Buyurtmangiz qabul qilindi! Tez orada operator aloqaga chiqadi.",
        "cancel": "❌ Buyurtma bekor qilindi.", "som": "so'm", "new": "🆕 Buyurtma",
    },
    "ru": {
        "hello": "Добро пожаловать! 👋", "enter": "🛍 Войти в меню",
        "ch_phone": "📱 Сменить номер", "ch_lang": "🌐 Сменить язык",
        "ask1": "📱 Отправьте свой номер (Telegram).", "share": "📱 Отправить номер",
        "ask2": "Ваш номер: {p}\nЕсли это ваш номер — нажмите «Отправить» ещё раз. Если другой — введите вручную.",
        "saved": "Номер сохранён ✅", "ask_loc": "📍 Отправьте вашу локацию.",
        "loc_btn": "📍 Отправить локацию",
        "too_far": "😔 Доставка в ваш район недоступна (далее 10 км).",
        "ask_com": "🏠 Добавьте комментарий (например: «рядом с оригинальным магазином») или /skip.",
        "sum": "🧾 Данные заказа:", "foods": "Блюда", "deliv": "Доставка",
        "jami": "ИТОГО", "q": "Подтверждаете?", "yes": "✅ Подтвердить", "no": "❌ Отменить",
        "ok": "✅ Заказ принят! Оператор скоро свяжется.",
        "cancel": "❌ Заказ отменён.", "som": "сум", "new": "🆕 Заказ",
    },
    "en": {
        "hello": "Welcome! 👋", "enter": "🛍 Enter menu",
        "ch_phone": "📱 Change number", "ch_lang": "🌐 Change language",
        "ask1": "📱 Share your phone number (Telegram).", "share": "📱 Share number",
        "ask2": "Your number: {p}\nIf correct — press Share again. If different — type it manually.",
        "saved": "Number saved ✅", "ask_loc": "📍 Send your location.",
        "loc_btn": "📍 Send location",
        "too_far": "😔 Delivery to your area is not available (over 10 km).",
        "ask_com": "🏠 Add a comment (e.g. «next to original shop») or /skip.",
        "sum": "🧾 Order details:", "foods": "Food", "deliv": "Delivery",
        "jami": "TOTAL", "q": "Confirm?", "yes": "✅ Confirm", "no": "❌ Cancel",
        "ok": "✅ Order accepted! Operator will contact you soon.",
        "cancel": "❌ Order cancelled.", "som": "so'm", "new": "🆕 Order",
    },
}

S = {}

def lang(cid):
    u = db("SELECT lang FROM users WHERE id=?", (cid,))
    return u[0] if u and u[0] else "uz"

def t(cid):
    return T[lang(cid)]

def btn(x, d):
    return types.InlineKeyboardButton(x, callback_data=d)

def main_menu(cid):
    tt = t(cid)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton(tt["enter"], web_app=types.WebAppInfo(SHOP_URL + "?lang=" + lang(cid))))
    kb.add(tt["ch_phone"], tt["ch_lang"])
    bot.send_message(cid, tt["hello"], reply_markup=kb)

def ask_lang(cid):
    kb = types.InlineKeyboardMarkup()
    kb.add(btn("🇺🇿 O'zbekcha", "lang:uz"))
    kb.add(btn("🇷🇺 Русский", "lang:ru"))
    kb.add(btn("🇬🇧 English", "lang:en"))
    bot.send_message(cid, "Tilni tanlang / Выберите язык / Choose language", reply_markup=kb)

def ask_phone1(cid):
    S[cid] = {"step": "phone1"}
    tt = t(cid)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton(tt["share"], request_contact=True))
    bot.send_message(cid, tt["ask1"], reply_markup=kb)

def ask_phone2(cid, p):
    S[cid] = {"step": "phone2"}
    tt = t(cid)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton(tt["share"], request_contact=True))
    bot.send_message(cid, tt["ask2"].format(p=p), reply_markup=kb)

def haversine(a, b, c, d):
    R = 6371.0
    p1, p2 = math.radians(a), math.radians(c)
    dp = math.radians(c - a)
    dl = math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))

def fee(km):
    if km > 10:
        return None
    if km <= 3:
        return 5000
    return 5000 + math.ceil(km - 3) * 1500

def show_summary(cid):
    tt = t(cid)
    s = S[cid]
    lines = [f"▪️ {n} x {q} = {prices.get(n, 0) * q:,} {tt['som']}" for n, q in s["items"].items()]
    food = sum(prices.get(n, 0) * q for n, q in s["items"].items())
    txt = "\n".join(lines)
    txt += f"\n💰 {tt['foods']}: {food:,} {tt['som']}"
    txt += f"\n🚗 {tt['deliv']} ({s['km']:.1f} km): {s['fee']:,} {tt['som']}"
    txt += f"\n💵 {tt['jami']}: {food + s['fee']:,} {tt['som']}"
    if s.get("comment"):
        txt += f"\n🏠 {s['comment']}"
    kb = types.InlineKeyboardMarkup()
    kb.add(btn(tt["yes"], "cf:yes"), btn(tt["no"], "cf:no"))
    bot.send_message(cid, tt["sum"] + "\n" + txt + "\n\n" + tt["q"], reply_markup=kb)
    S[cid]["step"] = "confirm"

@bot.message_handler(commands=["id"])
def gid(m):
    bot.send_message(m.chat.id, str(m.chat.id))

@bot.message_handler(commands=["start"])
def start(m):
    u = db("SELECT lang, phone FROM users WHERE id=?", (m.chat.id,))
    if u and u[0] and u[1]:
        main_menu(m.chat.id)
    elif u and u[0]:
        ask_phone1(m.chat.id)
    else:
        ask_lang(m.chat.id)

@bot.message_handler(commands=["skip"])
def skip(m):
    if S.get(m.chat.id, {}).get("step") == "order_comment":
        S[m.chat.id]["comment"] = ""
        show_summary(m.chat.id)

@bot.message_handler(content_types=["contact"])
def contact(m):
    cid = m.chat.id
    if m.contact.user_id != m.from_user.id:
        return
    p = m.contact.phone_number
    st = S.get(cid, {}).get("step")
    db("INSERT OR IGNORE INTO users (id) VALUES (?)", (cid,))
    db("UPDATE users SET phone=? WHERE id=?", (p, cid))
    if st == "phone1":
        ask_phone2(cid, p)
    else:
        S.pop(cid, None)
        bot.send_message(cid, t(cid)["saved"])
        main_menu(cid)

@bot.message_handler(content_types=["location"])
def loc(m):
    cid = m.chat.id
    if S.get(cid, {}).get("step") != "order_location":
        return
    la, lo = m.location.latitude, m.location.longitude
    km = haversine(SHOP_LAT, SHOP_LON, la, lo)
    f = fee(km)
    if f is None:
        bot.send_message(cid, t(cid)["too_far"])
        S.pop(cid, None)
        main_menu(cid)
        return
    S[cid].update(lat=la, lon=lo, km=km, fee=f, step="order_comment")
    bot.send_message(cid, t(cid)["ask_com"])

@bot.message_handler(content_types=["web_app_data"])
def shop(m):
    cid = m.chat.id
    try:
        raw = json.loads(m.web_app_data.data)
    except Exception as e:
        print("JSON err:", e)
        bot.send_message(cid, "⚠️ Xato: " + str(e))
        return
    items = extract(raw)
    if not items:
        bot.send_message(cid, "⚠️ Savat bo'sh! Mini App'dan qayta buyurtma bering.")
        return
    print("ITEMS:", items)
    S[cid] = {"step": "order_location", "items": items}
    tt = t(cid)
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(types.KeyboardButton(tt["loc_btn"], request_location=True))
    bot.send_message(cid, tt["ask_loc"], reply_markup=kb)

@bot.callback_query_handler(func=lambda c: True)
def cb(call):
    cid = call.message.chat.id
    a, _, v = call.data.partition(":")
    if a == "lang":
        db("INSERT OR IGNORE INTO users (id) VALUES (?)", (cid,))
        db("UPDATE users SET lang=? WHERE id=?", (v, cid))
        u = db("SELECT phone FROM users WHERE id=?", (cid,))
        if u and u[0]:
            main_menu(cid)
        else:
            ask_phone1(cid)
    elif a == "cf":
        s = S.get(cid, {})
        tt = t(cid)
        if v == "yes" and s.get("items"):
            num = db_insert("INSERT INTO orders (user_id, items) VALUES (?, ?)",
                            (cid, json.dumps(s["items"])))
            ph = db("SELECT phone FROM users WHERE id=?", (cid,))
            ph = ph[0] if ph else "-"
            food = sum(prices.get(n, 0) * q for n, q in s["items"].items())
            lines = [f"{n} x {q} = {prices.get(n, 0) * q:,}" for n, q in s["items"].items()]
            g = f"🆕 №{num}\n👤 {call.from_user.first_name}\n📱 {ph}\n\n" + "\n".join(lines)
            g += f"\n💰 {food:,}\n🚗 {s.get('km', 0):.1f} km: {s.get('fee', 0):,}\n💵 {food + s.get('fee', 0):,}"
            if s.get("comment"):
                g += f"\n🏠 {s['comment']}"
            try:
                bot.send_message(GROUP_ID, g)
                bot.send_location(GROUP_ID, s["lat"], s["lon"])
            except Exception as e:
                print("grp:", e)
            bot.send_message(cid, tt["ok"])
            S.pop(cid, None)
            main_menu(cid)
        else:
            bot.send_message(cid, tt["cancel"])
            S.pop(cid, None)
            main_menu(cid)
    bot.answer_callback_query(call.id)

@bot.message_handler(content_types=["text"])
def text(m):
    cid = m.chat.id
    tt = t(cid)
    st = S.get(cid, {}).get("step")
    tx = m.text.strip()
    try:
        if st == "phone2":
            dig = "".join(ch for ch in tx if ch.isdigit())
            if len(dig) >= 7:
                db("UPDATE users SET phone=? WHERE id=?", (tx, cid))
                S.pop(cid, None)
                bot.send_message(cid, tt["saved"])
                main_menu(cid)
            else:
                bot.send_message(cid, tt["ask2"].format(p=tx))
        elif st == "order_comment":
            S[cid]["comment"] = tx
            show_summary(cid)
        elif tx == tt["ch_lang"]:
            ask_lang(cid)
        elif tx == tt["ch_phone"]:
            ask_phone1(cid)
        else:
            main_menu(cid)
    except Exception as e:
        import traceback
        print("TEXT_ERR:", traceback.format_exc())
        try:
            bot.send_message(cid, "⚠️ XATO: " + str(e))
        except Exception:
            pass

def run_bot():
    print("🤖 Bot running...")
    bot.infinity_polling()

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
