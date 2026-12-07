import asyncio, os, re
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv
from database import init_db, create_order, get_orders, set_status
from config import PRODUCTS

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}

if not TOKEN:
    raise RuntimeError("Укажи BOT_TOKEN в .env")

bot = Bot(TOKEN)
dp = Dispatcher()
waiting_nick = {}

def main_menu():
    kb = InlineKeyboardBuilder()
    kb.button(text="⚓ Магазин магии", callback_data="shop")
    kb.button(text="📜 Мои заказы", callback_data="myorders")
    kb.adjust(1)
    return kb.as_markup()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "⚓ Добро пожаловать в Quiet Harbor!\n\n"
        "Здесь можно выбрать магическую силу для Minecraft-сервера.\n"
        "Пока это тестовая версия: реальные платежи и автоматическая выдача отключены.",
        reply_markup=main_menu()
    )

@dp.callback_query(F.data == "shop")
async def shop(call: CallbackQuery):
    kb = InlineKeyboardBuilder()
    for key, item in PRODUCTS.items():
        kb.button(text=f'{item["title"]} — {item["price"]} ₽', callback_data=f"buy:{key}")
    kb.adjust(1)
    await call.message.edit_text("🌊 Выбери магическую силу:", reply_markup=kb.as_markup())
    await call.answer()

@dp.callback_query(F.data.startswith("buy:"))
async def choose_product(call: CallbackQuery):
    key = call.data.split(":", 1)[1]
    if key not in PRODUCTS:
        await call.answer("Такого товара нет", show_alert=True); return
    waiting_nick[call.from_user.id] = key
    item = PRODUCTS[key]
    await call.message.answer(
        f'Ты выбрал: {item["title"]} ({item["price"]} ₽).\n'
        "Теперь отправь свой Minecraft Java никнейм (3–16 символов, латиница, цифры и _)."
    )
    await call.answer()

@dp.message(F.text)
async def receive_nick(message: Message):
    uid = message.from_user.id
    if uid not in waiting_nick:
        return
    nick = message.text.strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nick):
        await message.answer("Неверный формат ника. Пример: Steve_123. Попробуй ещё раз.")
        return
    key = waiting_nick.pop(uid)
    item = PRODUCTS[key]
    order_id = create_order(uid, message.from_user.username or "", nick, key, item["price"])
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Подтвердить тестовый заказ", callback_data=f"confirm:{order_id}")
    kb.button(text="❌ Отмена", callback_data="cancel")
    kb.adjust(1)
    await message.answer(
        f'Проверь заказ:\n\nСила: {item["title"]}\nНик: {nick}\nЦена: {item["price"]} ₽\n\n'
        "Это пока заявка без оплаты. Подтверди создание тестового заказа.",
        reply_markup=kb.as_markup()
    )

@dp.callback_query(F.data.startswith("confirm:"))
async def confirm(call: CallbackQuery):
    order_id = int(call.data.split(":")[1])
    await call.message.edit_text(
        f"Заказ №{order_id} создан со статусом «ожидает настройки оплаты».\n"
        "Не отправляй деньги переводом по реквизитам из чата. Когда платёжный провайдер будет подключён, здесь появится защищённая ссылка."
    )
    await call.answer()

@dp.callback_query(F.data == "cancel")
async def cancel(call: CallbackQuery):
    await call.message.edit_text("Заказ отменён. Нажми /start, чтобы вернуться в магазин.")
    await call.answer()

@dp.callback_query(F.data == "myorders")
async def myorders(call: CallbackQuery):
    rows = get_orders(user_id=call.from_user.id)
    if not rows:
        text = "У тебя пока нет заказов."
    else:
        text = "📜 Твои заказы:\n" + "\n".join(
            f'№{r[0]} — {PRODUCTS[r[4]]["title"]}, ник {r[3]}, статус: {r[6]}'
            for r in rows
        )
    await call.message.answer(text)
    await call.answer()

@dp.message(Command("admin"))
async def admin(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer("⚙️ Админ-команды:\n/orders — последние заказы\n/help_admin — справка")

@dp.message(Command("help_admin"))
async def help_admin(message: Message):
    if message.from_user.id in ADMIN_IDS:
        await message.answer(
            "Пока доступен просмотр заявок: /orders.\n"
            "Реальную выдачу и приём денег не включаем, пока не настроим проверяемый платёжный webhook и безопасное соединение с сервером."
        )

@dp.message(Command("orders"))
async def orders(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    rows = get_orders(limit=20)
    if not rows:
        await message.answer("Заказов пока нет."); return
    lines = [f"№{r[0]} | TG {r[1]} | {r[3]} | {PRODUCTS[r[4]]['title']} | {r[5]} ₽ | {r[6]}" for r in rows]
    await message.answer("Последние заказы:\n" + "\n".join(lines))

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
