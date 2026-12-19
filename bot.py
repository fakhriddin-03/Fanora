import os, json, sqlite3, threading
from flask import Flask, jsonify
from telebot import TeleBot, types

BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN yo'q! Render -> Environment Variables ga qo'shing.")
bot = TeleBot(BOT_TOKEN)
GROUP_ID = int(os.environ.get("GROUP_ID", "-5534735390"))

app = Flask(__name__)
@app.route("/")
def health(): return jsonify({"status":"ok"}),200
@app.route("/ping")
def ping(): return "pong",200

DB = os.environ.get("DB_PATH", "fanora.db")
def db(q,p=()):
    c=sqlite3.connect(DB)
    with c: r=c.execute(q,p).fetchone()
    c.close(); return r
def db_insert(q,p=()):
    c=sqlite3.connect(DB)
    with c: rid=c.execute(q,p).lastrowid
    c.close(); return rid
db("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, lang TEXT, phone TEXT)")
db("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, user_id INTEGER, items TEXT)")

# index.html MENU bilan AYNAN bir xil
menu = {
 "national":{"Osh":35000,"Uyg'urcha Lag'mon Katta":32000,"Qovurma Lag'mon":32000,"Qaynatma Sho'rva":25000,"Teftil":20000,"Mazza Tushenka":31000,"Non":5000},
 "fastfood":{"Shaurma (Kichik)":15000,"Shaurma (O'rta)":24000,"Shaurma (Katta)":32000,"Lavash 50 sm":25000,"Hot Dog":10000,"Hot Dog (Katta)":13000,"Hot Dog Baget":15000},
 "shashlik":{"Tovuq Qanotchalari 4X":25000,"Napoleon Shashlik":17500,"Kuskavoy Shashlik":18500,"G'ijduvon Shashlik":17500,"G'ijduvon 2X":28000,"Jiz (Qo'y go'shti)":270000,"Jiz (Mol go'shti)":170000,"Tovuq Tabaka":37000},
 "drinks":{"Cola 0,5L":9000,"Cola 1L":12000,"Cola 1,5L":18000,"Pepsi 0,5L":9000,"Pepsi 1L":12000,"Pepsi 1,5L":18000,"Fanta 0,5L":9000,"Fanta 1L":12000,"Fanta 1,5L":18000,"Choy":5000,"Kofe":5000},
 "salad":{"Sezar":38000,"Yaponcha salat":35000,"Mujskoy Kapriz":35000,"Majnuntol":35000,"Afina":35000,"Damskiy Kapriz":36000,"Olivye":27000,"Podvoduchka":27000,"Dexqoncha":19000,"Svejiy":15000},
}
prices={}
for c in menu.values(): prices.update(c)
carts={}

T={
 "uz":{"ask":"Telefon raqamingizni yuboring.","share":"📱 Raqamni yuborish","hello":"Xush kelibsiz! 👋","menu":"🍔 Menyu","cart":"🛒 Savat","lang":"🌐 Tilni o'zgartirish","choose":"Tanlang:","back":"⬅️ Orqaga","added":"Savatga qo'shildi ✅","empty":"Savat bo'sh.","total":"Jami","clear":"🗑 Tozalash","sum":"so'm","national":"🍲 Milliy & uyg'ur","fastfood":"🍔 Fastfood","shashlik":"🍢 Shashliklar","drinks":"🥤 Ichimliklar","salad":"🥗 Salatlar"},
 "ru":{"ask":"Отправьте свой номер телефона.","share":"📱 Отправить номер","hello":"Добро пожаловать! 👋","menu":"🍔 Меню","cart":"🛒 Корзина","lang":"🌐 Сменить язык","choose":"Выберите:","back":"⬅️ Назад","added":"Добавлено в корзину ✅","empty":"Корзина пуста.","total":"Итого","clear":"🗑 Очистить","sum":"сум","national":"🍲 Национальные","fastfood":"🍔 Фастфуд","shashlik":"🍢 Шашлыки","drinks":"🥤 Напитки","salad":"🥗 Салаты"},
 "en":{"ask":"Please share your phone number.","share":"📱 Share my number","hello":"Welcome! 👋","menu":"🍔 Menu","cart":"🛒 Cart","lang":"🌐 Change language","choose":"Choose:","back":"⬅️ Back","added":"Added to cart ✅","empty":"Your cart is empty.","total":"Total","clear":"🗑 Clear","sum":"so'm","national":"🍲 National","fastfood":"🍔 Fastfood","shashlik":"🍢 Kebabs","drinks":"🥤 Drinks","salad":"🥗 Salads"},
}
def get_lang(cid):
    u=db("SELECT lang FROM users WHERE id=?", (cid,))
    return u[0] if u and u[0] else "uz"
def button(t,d): return types.InlineKeyboardButton(t,callback_data=d)
def main_menu(cid):
    t=T[get_lang(cid)]
    kb=types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton("🛍 Fanora Shop", web_app=types.WebAppInfo("https://fakhriddin-03.github.io/Fanora/?lang="+get_lang(cid))))
    kb.add(t["menu"],t["cart"]); kb.add(t["lang"])
    bot.send_message(cid,t["hello"],reply_markup=kb)
def ask_language(cid):
    kb=types.InlineKeyboardMarkup()
    kb.add(button("🇺 O'zbekcha","lang:uz")); kb.add(button("🇷🇺 Русский","lang:ru")); kb.add(button("🇬 English","lang:en"))
    bot.send_message(cid,"Tilni tanlang / Выберите язык / Choose a language",reply_markup=kb)
def categories(t):
    kb=types.InlineKeyboardMarkup()
    for k in ["national","fastfood","shashlik","drinks","salad"]: kb.add(button(t[k],"cat:"+k))
    return kb

@bot.message_handler(commands=["id"])
def gid(m): bot.send_message(m.chat.id,str(m.chat.id))
@bot.message_handler(commands=["start"])
def start(m):
    u=db("SELECT phone FROM users WHERE id=?", (m.chat.id,))
    main_menu(m.chat.id) if (u and u[0]) else ask_language(m.chat.id)
@bot.message_handler(content_types=["contact"])
def contact(m):
    if m.contact.user_id!=m.from_user.id: return
    db("INSERT OR IGNORE INTO users (id) VALUES (?)", (m.chat.id,))
    db("UPDATE users SET phone=? WHERE id=?", (m.contact.phone_number,m.chat.id))
    main_menu(m.chat.id)
@bot.callback_query_handler(func=lambda c: True)
def clicks(call):
    cid,mid=call.message.chat.id,call.message.message_id
    a,_,v=call.data.partition(":")
    if a=="lang":
        db("INSERT OR IGNORE INTO users (id) VALUES (?)", (cid,)); db("UPDATE users SET lang=? WHERE id=?", (v,cid))
    t=T[get_lang(cid)]; note=None
    if a=="lang":
        if db("SELECT phone FROM users WHERE id=?", (cid,))[0]: main_menu(cid)
        else:
            kb=types.ReplyKeyboardMarkup(resize_keyboard=True,one_time_keyboard=True)
            kb.add(types.KeyboardButton(t["share"],request_contact=True))
            bot.send_message(cid,t["ask"],reply_markup=kb)
    elif a=="cat":
        kb=types.InlineKeyboardMarkup()
        for n,p in menu.get(v,{}).items(): kb.add(button(f"{n} - {p:,} {t['sum']}","add:"+n))
        kb.add(button(t["back"],"back"))
        bot.edit_message_text(t.get(v,t["choose"]),cid,mid,reply_markup=kb)
    elif a=="back": bot.edit_message_text(t["choose"],cid,mid,reply_markup=categories(t))
    elif a=="add":
        c=carts.setdefault(cid,{}); c[v]=c.get(v,0)+1; note=t["added"]
    elif a=="clear": carts.pop(cid,None); bot.edit_message_text(t["empty"],cid,mid)
    bot.answer_callback_query(call.id,note)
@bot.message_handler(content_types=["text"])
def texts(m):
    cid=m.chat.id; t=T[get_lang(cid)]
    if m.text==t["menu"]: bot.send_message(cid,t["choose"],reply_markup=categories(t))
    elif m.text==t["lang"]: ask_language(cid)
    elif m.text==t["cart"]:
        c=carts.get(cid)
        if not c: bot.send_message(cid,t["empty"]); return
        lines=[f"{n} x {q} = {prices[n]*q:,} {t['sum']}" for n,q in c.items()]
        tot=sum(prices[n]*q for n,q in c.items())
        kb=types.InlineKeyboardMarkup(); kb.add(button(t["clear"],"clear"))
        bot.send_message(cid,"\n".join(lines)+f"\n\n{t['total']}: {tot:,} {t['sum']}",reply_markup=kb)
@bot.message_handler(content_types=["web_app_data"])
def shop(m):
    cid=m.chat.id; t=T[get_lang(cid)]
    items=json.loads(m.web_app_data.data)
    lines=[f"{n} x {q} = {prices.get(n,0)*q:,} {t['sum']}" for n,q in items.items()]
    tot=sum(prices.get(n,0)*q for n,q in items.items())
    text="\n".join(lines)+f"\n\n{t['total']}: {tot:,} {t['sum']}"
    num=db_insert("INSERT INTO orders (user_id,items) VALUES (?,?)", (cid,m.web_app_data.data))
    ph=db("SELECT phone FROM users WHERE id=?", (cid,)); ph=ph[0] if ph else "-"
    try: bot.send_message(GROUP_ID,f"🆕 Buyurtma №{num}\n👤 {m.from_user.first_name}\n📱 {ph}\n\n{text}")
    except Exception as e: print("group err:",e)
    bot.send_message(cid,f"✅ №{num}\n{text}")

def run_bot():
    print("🤖 Bot running..."); bot.infinity_polling()
if __name__=="__main__":
    threading.Thread(target=run_bot,daemon=True).start()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
