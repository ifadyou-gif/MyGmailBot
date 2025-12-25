import telebot
from telebot import types
import sqlite3
import time
import re
from datetime import datetime
from threading import Thread # সার্ভার এর জন্য
from flask import Flask, request # সার্ভার এর জন্য

# ================= CONFIGURATION =================
API_TOKEN = '8376530395:AAHzlgjPVZzA80Wq1j-zXliwWtsYW-vR1Ng'
ADMIN_ID = 5412758844 

PAYMENT_CHANNEL_LINK = "https://t.me/tasshqj_bot"
HELP_CHANNEL_LINK = "https://t.me/tasshqj_bot"

REQUIRED_CHANNELS = [
    {"id": "@tasshqj_bot"},
    {"id": "@tasshqj_bot"}
]

GMAIL_PRICE = 5 
MIN_WITHDRAW = 20

bot = telebot.TeleBot(API_TOKEN)
app = Flask(__name__) # ফ্লাস্ক অ্যাপ

# ================= SERVER FOR 24/7 (Keep Alive) =================
@app.route('/')
def home():
    return "Bot is running 24/7!"

def run():
    # পোর্ট 8080 বা আপনার সার্ভারের পোর্ট
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ================= DATABASE =================
conn = sqlite3.connect('bot_database.db', check_same_thread=False)
cursor = conn.cursor()

def init_db():
    cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                        user_id INTEGER PRIMARY KEY,
                        name TEXT,
                        balance INTEGER DEFAULT 0,
                        joined_date TEXT,
                        is_blocked INTEGER DEFAULT 0
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS orders (
                        order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        gmail TEXT,
                        password TEXT,
                        status TEXT,
                        timestamp TEXT
                    )''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS withdrawals (
                        withdraw_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        amount INTEGER,
                        number TEXT,
                        method TEXT,
                        status TEXT
                    )''')
    conn.commit()

init_db()

# ================= HELPER FUNCTIONS =================
def is_user_joined(user_id):
    try:
        for channel in REQUIRED_CHANNELS:
            status = bot.get_chat_member(channel["id"], user_id).status
            if status not in ['member', 'administrator', 'creator']:
                return False
        return True
    except Exception as e:
        return True 

def get_user(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    return cursor.fetchone()

def register_user(user_id, name):
    if not get_user(user_id):
        cursor.execute("INSERT INTO users (user_id, name, joined_date) VALUES (?, ?, ?)", 
                       (user_id, name, datetime.now().strftime("%Y-%m-%d")))
        conn.commit()
        try:
            bot.send_message(ADMIN_ID, f"new members 🥵\nNew Referral Joined! 🙋🏻\n\n{name} joined using your bot.\nTim : {datetime.now().strftime('%H:%M:%S')}")
        except:
            pass

def update_balance(user_id, amount):
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()

def block_user_db(user_id):
    cursor.execute("UPDATE users SET is_blocked = 1 WHERE user_id = ?", (user_id,))
    conn.commit()

def is_valid_gmail(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
    return re.match(pattern, email)

# ================= KEYBOARDS =================
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("📧 𝗦𝗘𝗟𝗟 𝗚𝗠𝗔𝗜𝗟")
    btn2 = types.KeyboardButton("👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘")
    btn3 = types.KeyboardButton("💳 𝗪𝗜𝗧𝗛𝗗𝗥𝗔𝗪")
    btn4 = types.KeyboardButton("💼 𝗣𝗥𝗜𝗖𝗘 𝗟𝗜𝗦𝗧")
    btn5 = types.KeyboardButton("🛟 𝗦𝗨𝗣𝗣𝗢𝗥𝗧")
    markup.add(btn1, btn2, btn3, btn4, btn5)
    return markup

def admin_panel_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("List All Gmail")
    btn2 = types.KeyboardButton("Pending Withdrawals")
    btn3 = types.KeyboardButton("Block User")
    btn4 = types.KeyboardButton("Back to Home")
    markup.add(btn1, btn2, btn3, btn4)
    return markup

# ================= HANDLERS =================

@bot.message_handler(commands=['admin'])
def trap_admin_command(message):
    user_id = message.chat.id
    if user_id != ADMIN_ID:
        block_user_db(user_id)
        bot.send_message(user_id, "❌ এই কমান্ড ব্যবহার করার অনুমতি নেই আপনি যেইটা ব্যবহার করেছেন এর জন্য আপনার একাউন্ট ব্লক করা হলো 💔")
    else:
        bot.send_message(user_id, "Boss, please use /meraz to login.")

@bot.message_handler(commands=['meraz'])
def admin_login_start(message):
    msg = bot.send_message(message.chat.id, "🔐 Enter Admin ID to Login:")
    bot.register_next_step_handler(msg, verify_admin_login)

def verify_admin_login(message):
    try:
        input_id = int(message.text)
        if input_id == ADMIN_ID:
            bot.send_message(message.chat.id, "✅ Welcome Boss!", reply_markup=admin_panel_markup())
        else:
            bot.send_message(message.chat.id, "❌ Wrong Admin ID.")
    except:
        bot.send_message(message.chat.id, "❌ Invalid Input.")

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.chat.id
    name = message.from_user.first_name
    register_user(user_id, name)
    user = get_user(user_id)
    if user and user[4] == 1: 
        bot.send_message(user_id, "⛔ You are blocked from this bot.")
        return

    if not is_user_joined(user_id):
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_payment = types.InlineKeyboardButton(text="Payment CL1", url=PAYMENT_CHANNEL_LINK)
        btn_help = types.InlineKeyboardButton(text="Help CL 2", url=HELP_CHANNEL_LINK)
        btn_verify = types.InlineKeyboardButton(text="Verify Now ✅", callback_data="check_join")
        markup.add(btn_payment, btn_help)
        markup.add(btn_verify)
        
        text = """
┏━━━━━━━━━━━━━━━━━━━━━━━━┓
           🅖🅜🅐🅘🅛 🅢🅔🅛🅛 🅑🅞🅣
┗━━━━━━━━━━━━━━━━━━━━━━━━┛

🎯 𝗙𝗢𝗟𝗟𝗢𝗪 𝗧𝗛𝗘𝗦𝗘 𝗦𝗧𝗘𝗣𝗦:
▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰
┌ ❶ Join All Channels Below
├ ❷ Visit Each Link
└ ❸ Click Verify Button

⚠️  𝗥𝗘𝗤𝗨𝗜𝗥𝗘𝗗: Must join all channels!
"""
        bot.send_message(user_id, text, reply_markup=markup)
    else:
        intro_text = """
What can this bot do?

আমাদের বটে আপনারা জিমেইল খুলে প্রতিদিন ২০০/৩০০ টাকা ইনকাম করতে পারবেন।

অবশ্যই ফ্রেশ জিমেইল দিবেন। উল্টা পাল্টা জিমেইল দিলে বট থেকে ব্যান খাবেন।
"""
        bot.send_message(user_id, intro_text, reply_markup=main_menu())

@bot.callback_query_handler(func=lambda call: call.data == "check_join")
def check_join_callback(call):
    if is_user_joined(call.message.chat.id):
        bot.delete_message(call.message.chat.id, call.message.message_id)
        bot.send_message(call.message.chat.id, "✅ Verified! Welcome.", reply_markup=main_menu())
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined all channels yet!", show_alert=True)

@bot.message_handler(func=lambda message: message.text == "📧 𝗦𝗘𝗟𝗟 𝗚𝗠𝗔𝗜𝗟")
def sell_gmail_step1(message):
    user = get_user(message.chat.id)
    if user and user[4] == 1:
        bot.send_message(message.chat.id, "⛔ You are blocked.")
        return
    msg = bot.send_message(message.chat.id, "📧 𝗦𝗘𝗡𝗗 𝗬𝗢𝗨𝗥 𝗚𝗠𝗔𝗜𝗟 𝗔𝗗𝗗𝗥𝗘𝗦𝗦")
    bot.register_next_step_handler(msg, process_gmail_input)

def process_gmail_input(message):
    gmail = message.text.strip()
    if not is_valid_gmail(gmail):
        bot.send_message(message.chat.id, "আপনি যেভাবে দিয়েছেন এটা কোনো Gmail না❌😇\nexample:alluserlove143@gmail.com")
        return
    msg = bot.send_message(message.chat.id, "🔒 জিমেইল সেভ হয়েছে। এখন আপনার Gmail Password পাঠান।")
    bot.register_next_step_handler(msg, process_pass_input, gmail)

def process_pass_input(message, gmail):
    password = message.text
    user_id = message.chat.id
    preview_text = f"┌─ 📋 𝐏𝐑𝐄𝐕𝐈𝐄𝐖 ─┐\n│\n├ 📧 𝐆𝐦𝐚𝐢𝐥: {gmail}\n├ 🔐 𝐏𝐚𝐬𝐬𝐰𝐨𝐫𝐝: {password}\n│\n└────────────\n\n✅ তথ্য সাবমিট করতে 'সাবমিট' বাটনে ক্লিক করুন"
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("সাবমিট ✅", callback_data=f"sub_mail|{gmail}|{password}"),
               types.InlineKeyboardButton("বাতিল ❌", callback_data="cancel_mail"))
    bot.send_message(user_id, preview_text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("sub_mail"))
def submit_mail(call):
    try:
        _, gmail, password = call.data.split("|")
        user_id = call.message.chat.id
        cursor.execute("INSERT INTO orders (user_id, gmail, password, status, timestamp) VALUES (?, ?, ?, ?, ?)",
                       (user_id, gmail, password, "Pending", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        order_id = cursor.lastrowid
        bot.delete_message(user_id, call.message.message_id)
        bot.send_message(user_id, f"✅ আপনার অর্ডার সাবমিট হয়েছে!\n\n📦 অর্ডার নম্বর: #{order_id}\n🕐 স্ট্যাটাস: পেন্ডিং\n⏳ সময়: ২৪-৪৮ ঘন্টা")
        
        admin_markup = types.InlineKeyboardMarkup()
        admin_markup.add(types.InlineKeyboardButton("Approve ✅", callback_data=f"adm_app|{order_id}|{user_id}"),
                         types.InlineKeyboardButton("Reject ❌", callback_data=f"adm_rej|{order_id}|{user_id}"))
        bot.send_message(ADMIN_ID, f"NEW\n\nনতুন টাস্ক!\n\nID Task ID: #{order_id}\n📧 Mail: `{gmail}`\n🔐 Pass: `{password}`", parse_mode="Markdown", reply_markup=admin_markup)
    except:
        bot.send_message(call.message.chat.id, "Error.")

@bot.callback_query_handler(func=lambda call: call.data == "cancel_mail")
def cancel_mail(call):
    bot.delete_message(call.message.chat.id, call.message.message_id)
    bot.send_message(call.message.chat.id, "বাতিল করা হয়েছে")

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_app"))
def admin_approve_mail(call):
    if call.from_user.id != ADMIN_ID: return
    _, order_id, user_id = call.data.split("|")
    cursor.execute("SELECT status FROM orders WHERE order_id=?", (order_id,))
    if cursor.fetchone()[0] == 'Approved': return
    cursor.execute("UPDATE orders SET status='Approved' WHERE order_id=?", (order_id,))
    update_balance(user_id, GMAIL_PRICE)
    conn.commit()
    bot.edit_message_text(f"✅ Order #{order_id} Approved.", chat_id=ADMIN_ID, message_id=call.message.message_id)
    bot.send_message(user_id, f"✅ আপনার জিমেইল অর্ডার #{order_id} অ্যাপ্রুভ হয়েছে। {GMAIL_PRICE} টাকা যোগ হয়েছে।")

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_rej"))
def admin_reject_mail(call):
    if call.from_user.id != ADMIN_ID: return
    _, order_id, user_id = call.data.split("|")
    cursor.execute("UPDATE orders SET status='Rejected' WHERE order_id=?", (order_id,))
    conn.commit()
    bot.edit_message_text(f"❌ Order #{order_id} Rejected.", chat_id=ADMIN_ID, message_id=call.message.message_id)
    bot.send_message(user_id, f"❌ আপনার জিমেইল অর্ডার #{order_id} বাতিল করা হয়েছে।")

@bot.message_handler(func=lambda message: message.text == "💼 𝗣𝗥𝗜𝗖𝗘 𝗟𝗜𝗦𝗧")
def price_list(message):
    bot.send_message(message.chat.id, f"💼 𝗣𝗥𝗜𝗖𝗘 𝗟𝗜𝗦𝗧\n━━━━━━━━━━━━━━\n📧 𝗙𝗿𝗲𝘀𝗵 𝗚𝗺𝗮𝗶𝗹 — {GMAIL_PRICE} ৳\n━━━━━━━━━━━━━━")

@bot.message_handler(func=lambda message: message.text == "💳 𝗪𝗜𝗧𝗛𝗗𝗥𝗔𝗪")
def withdraw_menu(message):
    user = get_user(message.chat.id)
    if user and user[2] < MIN_WITHDRAW:
        bot.send_message(message.chat.id, f"❌ Insufficient Balance\n\n╰┈➤ 💰 Your Balance: {user[2]} Tk\n╰┈➤ 🎯 Minimum Withdraw: {MIN_WITHDRAW} Tk")
    else:
        msg = bot.send_message(message.chat.id, "আপনার বিকাশ নম্বর দিন:")
        bot.register_next_step_handler(msg, process_withdraw, user[2])

def process_withdraw(message, balance):
    number = message.text
    user_id = message.chat.id
    cursor.execute("INSERT INTO withdrawals (user_id, amount, number, method, status) VALUES (?, ?, ?, ?, ?)", (user_id, balance, number, "Bkash", "Pending"))
    cursor.execute("UPDATE users SET balance = 0 WHERE user_id = ?", (user_id,))
    conn.commit()
    bot.send_message(user_id, "✅ আপনার উইথড্র রিকোয়েস্ট সাবমিট হয়েছে।")
    bot.send_message(ADMIN_ID, f"Withdraw ✨\nNEW\n\nID: #{cursor.lastrowid}\nUser: {message.from_user.first_name}\nAmount: {balance}\nNumber: {number}\n\n> Approve: /approve_withdraw {user_id} {balance}\n* Cancel: /cancel_withdraw {user_id} {balance}")

@bot.message_handler(func=lambda message: message.text == "👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘")
def user_profile(message):
    user = get_user(message.chat.id)
    bot.send_message(message.chat.id, f"✨ 𝐔𝐒𝐄𝐑 𝐏𝐑𝐎𝐅𝐈𝐋𝐄 ✨\n\n👤 Name: {user[1]}\n🆔 ID: {user[0]}\n╰┈➤ 💰 Balance: {user[2]} Tk")

@bot.message_handler(func=lambda message: message.text == "🛟 𝗦𝗨𝗣𝗣𝗢𝗥𝗧")
def support_menu(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Admin Chat 😇", url=f"tg://user?id={ADMIN_ID}"),
               types.InlineKeyboardButton("Join Support Group 🤖", url="https://t.me/tasshqj_bot"))
    bot.send_message(message.chat.id, "🛟 𝗦𝗨𝗣𝗣𝗢𝗥𝗧\n\nকোনো সমস্যা হলে মেসেজ দিন।", reply_markup=markup)

@bot.message_handler(commands=['approve_withdraw'])
def approve_wd_cmd(message):
    if message.chat.id != ADMIN_ID: return
    try:
        parts = message.text.split()
        bot.send_message(parts[1], f"✅ আপনার {parts[2]} টাকা উইথড্র সফল হয়েছে!")
        bot.send_message(ADMIN_ID, "Success.")
    except: pass

@bot.message_handler(commands=['cancel_withdraw'])
def cancel_wd_cmd(message):
    if message.chat.id != ADMIN_ID: return
    try:
        parts = message.text.split()
        update_balance(parts[1], int(parts[2]))
        bot.send_message(parts[1], "❌ উইথড্র বাতিল এবং টাকা ফেরত।")
        bot.send_message(ADMIN_ID, "Refunded.")
    except: pass

@bot.message_handler(func=lambda message: message.chat.id == ADMIN_ID and message.text == "Back to Home")
def back_home_admin(message):
    bot.send_message(message.chat.id, "Back to Main Menu", reply_markup=main_menu())

@bot.message_handler(func=lambda message: message.chat.id == ADMIN_ID and message.text == "List All Gmail")
def list_all_gmails(message):
    cursor.execute("SELECT * FROM orders WHERE status='Pending'")
    orders = cursor.fetchall()
    if not orders:
        bot.send_message(ADMIN_ID, "No pending orders.")
        return
    for order in orders:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("Approve", callback_data=f"adm_app|{order[0]}|{order[1]}"),
                   types.InlineKeyboardButton("Reject", callback_data=f"adm_rej|{order[0]}|{order[1]}"))
        bot.send_message(ADMIN_ID, f"NEW\nTask ID: #{order[0]}\nUser: {order[1]}\n\n📧: {order[2]}\n🔐: {order[3]}", reply_markup=markup)

@bot.message_handler(func=lambda message: message.chat.id == ADMIN_ID and message.text == "Block User")
def block_user_ui(message):
    msg = bot.send_message(ADMIN_ID, "Enter User ID:")
    bot.register_next_step_handler(msg, lambda m: bot.send_message(ADMIN_ID, f"Action for {m.text}", reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Block", callback_data=f"block|{m.text}"), types.InlineKeyboardButton("Unblock", callback_data=f"unblock|{m.text}"))))

@bot.callback_query_handler(func=lambda call: call.data.startswith(("block", "unblock")))
def block_action(call):
    if call.from_user.id != ADMIN_ID: return
    act, uid = call.data.split("|")
    cursor.execute("UPDATE users SET is_blocked=? WHERE user_id=?", (1 if act=="block" else 0, uid))
    conn.commit()
    bot.send_message(ADMIN_ID, f"User {uid} {act}ed.")

# Keep Alive & Run
keep_alive() # সার্ভার স্টার্ট
print("Bot is running...")
bot.infinity_polling()