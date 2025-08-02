import discord
from discord.ext import commands
import json, os, time, random, asyncio
import threading
import tkinter as tk
from tkinter import simpledialog, messagebox

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.voice_states = True
bot = commands.Bot(command_prefix='!', intents=intents)

DATA_FILE = 'wallets.json'
TOKEN_NAME = 'MOP Coin'
DAILY_REWARD = 100  # مكافأة يومية
GEN_REWARD = 100
GEN_COST = 1000
FILE_PATH = r"C:\Users\BADRO INFO\Desktop\قاهرة الفيروسات\message.txt"
GENERATOR_ROLES = ["Generator", "Admin"]

def load_wallets():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w') as f: json.dump({}, f)
    with open(DATA_FILE, 'r') as f: return json.load(f)

def save_wallets(data):
    with open(DATA_FILE, 'w') as f: json.dump(data, f, indent=4)

def ensure_user(data, uid):
    if str(uid) not in data:
        data[str(uid)] = {
            "balance": 0, 
            "xp": 0, 
            "level": 1, 
            "last_daily": 0
        }

def add_xp(data, uid, amt):
    ensure_user(data, uid)
    u = data[str(uid)]
    u["xp"] += amt
    leveled = False
    while u["xp"] >= u["level"] * 100:
        u["xp"] -= u["level"] * 100
        u["level"] += 1
        leveled = True
    return leveled, u["level"]

@bot.event
async def on_ready():
    print(f"✅ البوت شغّال كـ: {bot.user.name}")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.NotOwner):
        await ctx.send("❌ فقط مالك البوت يمكنه استخدام هذا الأمر.")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ تحتاج صلاحية `Administrator`.")
    elif isinstance(error, commands.MissingAnyRole):
        await ctx.send(f"❌ تحتاج دور واحد من {GENERATOR_ROLES}.")
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("❌ يرجى إدخال جميع المعطيات المطلوبة للأمر.")
    else:
        raise error

@bot.event
async def on_message(msg):
    if msg.author.bot: return
    data = load_wallets()
    leveled, lvl = add_xp(data, msg.author.id, 5)
    save_wallets(data)
    if leveled:
        await msg.channel.send(f"🎉 {msg.author.mention} وصلت إلى المستوى {lvl}!")
    await bot.process_commands(msg)

@bot.event
async def on_voice_state_update(member, before, after):
    if member.bot: return
    if after.channel and not before.channel:
        await asyncio.sleep(60)
        data = load_wallets()
        leveled, lvl = add_xp(data, member.id, 10)
        save_wallets(data)
        if leveled and member.guild.system_channel:
            await member.guild.system_channel.send(f"🎉 {member.mention} وصلت إلى المستوى {lvl}!")

@bot.command()
async def daily(ctx):
    data = load_wallets()
    ensure_user(data, ctx.author.id)
    now = time.time()
    if now - data[str(ctx.author.id)].get("last_daily", 0) < 12*60*60:
        await ctx.send(f"❌ يجب الانتظار 12 ساعة بين كل مرة تستخدم فيها !daily.")
        return
    data[str(ctx.author.id)]["balance"] += DAILY_REWARD
    data[str(ctx.author.id)]["last_daily"] = now
    save_wallets(data)
    await ctx.send(embed=discord.Embed(title="🎁 Daily MOP",
                                       description=f"أخذت {DAILY_REWARD} {TOKEN_NAME}!",
                                       color=0x00ff00))

@bot.command()
async def gen(ctx):
    data = load_wallets()
    ensure_user(data, ctx.author.id)
    user_data = data[str(ctx.author.id)]

    if user_data["balance"] < GEN_COST:
        await ctx.author.send(f"❌ يجب أن تمتلك على الأقل {GEN_COST} {TOKEN_NAME} لاستخدام الأمر !gen.")
        return

    user_data["balance"] -= GEN_COST
    reward_total = GEN_REWARD + DAILY_REWARD
    user_data["balance"] += reward_total
    save_wallets(data)

    try:
        with open(FILE_PATH, 'r', encoding='utf-8') as f:
            lines = [l.strip() for l in f if l.strip()]
        if not lines:
            return await ctx.author.send("⚠️ الملف فارغ.")
        random_line = random.choice(lines)
    except Exception as e:
        return await ctx.author.send(f"❌ خطأ في قراءة الملف: {e}")

    embed = discord.Embed(title="🎁 مكافأة !gen", color=0x00ff00)
    embed.add_field(name="السلام عليكم", value=f"{ctx.author.mention}، تم خصم {GEN_COST} {TOKEN_NAME} من رصيدك.", inline=False)
    embed.add_field(name="المكافأة", value=f"حصلت على {reward_total} {TOKEN_NAME} بالإضافة إلى حساب خاص.", inline=False)
    embed.add_field(name="الرصيد الحالي", value=f"{user_data['balance']} {TOKEN_NAME}", inline=False)
    embed.add_field(name="الحساب المرسل", value=random_line, inline=False)
    embed.set_footer(text="شكراً لاستخدامك بوتنا! 🌟")

    await ctx.author.send(embed=embed)

@bot.command(aliases=["bal"])
async def balance(ctx):
    data = load_wallets()
    ensure_user(data, ctx.author.id)
    bal = data[str(ctx.author.id)]["balance"]
    await ctx.send(embed=discord.Embed(title="💼 رصيدك", description=f"{bal} {TOKEN_NAME}", color=0x3498db))

@bot.command()
async def give(ctx, member: discord.Member, amount: int):
    data = load_wallets()
    ensure_user(data, ctx.author.id)
    ensure_user(data, member.id)
    if amount <= 0 or data[str(ctx.author.id)]["balance"] < amount:
        return await ctx.send("❌ الرصيد غير كافي.")
    data[str(ctx.author.id)]["balance"] -= amount
    data[str(member.id)]["balance"] += amount
    save_wallets(data)
    await ctx.send(embed=discord.Embed(title="✅ تحويل", description=f"{amount} {TOKEN_NAME} إلى {member.mention}", color=0x00ff00))

@bot.command()
async def mop(ctx):
    await ctx.send(embed=discord.Embed(title="🔷 MOP Coin", description="قائمة الأوامر:", color=0xf1c40f)
                 .add_field(name="!daily", value="مكافأة كل 12 ساعة", inline=True)
                 .add_field(name="!gen", value="احصل على مكافأة عبر الأمر الخاص", inline=True)
                 .add_field(name="!give", value="تحويل عملة", inline=True)
                 .add_field(name="!bal", value="عرض رصيدك", inline=True))

@bot.command()
async def top(ctx):
    data = load_wallets()
    top_list = sorted(data.items(), key=lambda x: x[1]["balance"], reverse=True)[:10]
    embed=discord.Embed(title="🏆 أغنى 10 أعضاء", color=0xffd700)
    for idx,(uid,info) in enumerate(top_list,1):
        try:
            u = await bot.fetch_user(int(uid))
            embed.add_field(name=f"{idx}. {u.name}", value=f"{info['balance']} {TOKEN_NAME}")
        except: pass
    await ctx.send(embed=embed)

@bot.command()
async def rank(ctx, member: discord.Member=None):
    mem = member or ctx.author
    data = load_wallets()
    ensure_user(data, mem.id)
    info = data[str(mem.id)]
    await ctx.send(embed=discord.Embed(title=f"📊 رتبة {mem.name}", color=0x00ffff)
                   .add_field(name="المستوى", value=info["level"], inline=True)
                   .add_field(name="XP", value=info["xp"], inline=True))

@bot.command()
async def avatar(ctx, member: discord.Member=None):
    mem = member or ctx.author
    await ctx.send(embed=discord.Embed(title=f"🖼️ صورة {mem.name}", color=0x7289da).set_image(url=mem.avatar.url))

@bot.command()
async def userinfo(ctx, member: discord.Member=None):
    mem = member or ctx.author
    await ctx.send(embed=discord.Embed(title=f"👤 {mem.name}", color=0x3498db)
                   .add_field(name="ID", value=mem.id)
                   .add_field(name="انضم في", value=mem.joined_at.strftime("%Y‑%m‑%d"))
                   .set_thumbnail(url=mem.avatar.url))

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason=None):
    await member.ban(reason=reason)
    await ctx.send(f"🚫 تم حظر {member.name}")

@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason=None):
    await member.kick(reason=reason)
    await ctx.send(f"👢 تم طرد {member.name}")

@bot.command()
@commands.has_permissions(administrator=True)
async def kb(ctx):
    await ctx.send("⌨️ أمر KB الإداري")

# أوامر إضافية

@bot.command()
async def feedback(ctx, *, message):
    print(f"[DEBUG] feedback command triggered by {ctx.author}")
    channel = discord.utils.get(ctx.guild.text_channels, name="feedback")
    if not channel:
        await ctx.send("⚠️ ما لقيت قناة باسم feedback.")
        return
    await channel.send(f"📩 اقتراح/شكوى من {ctx.author.mention}: {message}")
    await ctx.send("✅ تم إرسال الاقتراح/الشكوى. شكراً لك!")

@bot.command()
async def rps(ctx, choice: str):
    print(f"[DEBUG] rps command triggered by {ctx.author} with choice {choice}")
    choices = ["حجر", "ورقة", "مقص"]
    bot_choice = random.choice(choices)
    user_choice = choice.strip()
    if user_choice not in choices:
        await ctx.send("❌ اختار واحد من: حجر، ورقة، مقص.")
        return
    result = ""
    if user_choice == bot_choice:
        result = "تعادل!"
    elif (user_choice == "حجر" and bot_choice == "مقص") or \
         (user_choice == "ورقة" and bot_choice == "حجر") or \
         (user_choice == "مقص" and bot_choice == "ورقة"):
        result = "أنت فزت! 🎉"
    else:
        result = "البوت فاز! 😢"
    await ctx.send(f"أنت اخترت: {user_choice}\nالبوت اختار: {bot_choice}\nالنتيجة: {result}")

@bot.command()
async def remind(ctx, minutes: int, *, text):
    print(f"[DEBUG] remind command triggered by {ctx.author} with minutes {minutes} and text {text}")
    await ctx.send(f"⏰ تم ضبط التذكير بعد {minutes} دقيقة.")
    await asyncio.sleep(minutes*60)
    await ctx.send(f"{ctx.author.mention} تذكير: {text}")

@bot.command()
async def guess(ctx, number: int):
    print(f"[DEBUG] guess command triggered by {ctx.author} with number {number}")
    if number < 1 or number > 10:
        await ctx.send("❌ الرجاء اختيار رقم من 1 إلى 10 فقط.")
        return
    correct = random.randint(1,10)
    if number == correct:
        await ctx.send(f"🎉 صح! الرقم الصحيح هو {correct}.")
    else:
        await ctx.send(f"❌ غلط! الرقم الصحيح كان {correct}.")


def open_transfer_gui():
    def transfer():
        uid_str = name_entry.get().strip()
        amount_str = amount_entry.get().strip()

        if not uid_str or not amount_str.isdigit():
            messagebox.showerror("خطأ", "يرجى إدخال ID ومبلغ صحيح.")
            return

        try:
            uid = int(uid_str)
        except ValueError:
            messagebox.showerror("خطأ", "ID غير صالح.")
            return

        amount = int(amount_str)
        if amount <= 0:
            messagebox.showerror("خطأ", "المبلغ يجب أن يكون أكبر من 0.")
            return

        data = load_wallets()
        ensure_user(data, uid)
        data[str(uid)]["balance"] += amount
        save_wallets(data)

        messagebox.showinfo("نجاح", f"تم تحويل {amount} MOP Coin إلى المستخدم ID: {uid}")

    root = tk.Tk()
    root.title("تحويل MOP Coin")

    tk.Label(root, text="ID المستخدم:").grid(row=0, column=0, padx=10, pady=5)
    name_entry = tk.Entry(root)
    name_entry.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(root, text="المبلغ (MOP):").grid(row=1, column=0, padx=10, pady=5)
    amount_entry = tk.Entry(root)
    amount_entry.grid(row=1, column=1, padx=10, pady=5)

    tk.Button(root, text="تحويل", command=transfer).grid(row=2, column=0, columnspan=2, pady=10)

    root.mainloop()


def get_token_gui():
    def run_bot():
        token = token_entry.get().strip()
        if not token:
            messagebox.showerror("خطأ", "لا يمكن ترك التوكن فارغاً!")
            return
        
        def start_bot():
            bot.run(token)
        threading.Thread(target=start_bot, daemon=True).start()


    def open_transfer():
        open_transfer_gui()

    root = tk.Tk()
    root.title("تشغيل البوت")

    tk.Label(root, text="أدخل توكن البوت:").grid(row=0, column=0, padx=10, pady=10)
    token_entry = tk.Entry(root, show="*", width=40)
    token_entry.grid(row=0, column=1, padx=10, pady=10)

    tk.Button(root, text="تشغيل البوت", command=run_bot).grid(row=1, column=0, padx=10, pady=10)
    tk.Button(root, text="تحويل عملة", command=open_transfer).grid(row=1, column=1, padx=10, pady=10)

    root.mainloop()


if __name__ == "__main__":
    get_token_gui()
