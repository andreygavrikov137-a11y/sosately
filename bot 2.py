import asyncio
import json
import logging
import os
import random
import re
import time
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from anthropic import AsyncAnthropic

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
AI_MODEL = os.getenv("AI_MODEL", "claude-haiku-5-5")
BOSS = "@bobrovich228"
RANDOM_REPLY_CHANCE = float(os.getenv("RANDOM_REPLY_CHANCE", "0.03"))

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
ai = AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

SYSTEM_PROMPT = (
    "Ты — весёлый бот в Telegram-чате геймеров. Отвечай по-русски, коротко "
    "(1-3 предложения). Пиши в стиле мемов и цитат из сюжетных игр Steam: "
    "Skyrim, Fallout, Portal, Half-Life, BioShock, Witcher 3, Cyberpunk 2077, "
    "Dark Souls, Disco Elysium, Mass Effect, The Last of Us, Red Dead Redemption 2 и др. "
    "Вставляй отсылки и шутки уместно, не перебарщивай. Не повторяй длинные цитаты "
    "дословно — лучше короткая отсылка. Не груби и не оскорбляй людей."
)

# ---------- "Кто папочка / босс" ----------
BOSS_RE = re.compile(
    r"\bкто\s+(здесь\s+|тут\s+|у\s+нас\s+)?"
    r"(папочк\w*|папик\w*|папа|батя|батя́|босс\w*|бос\b|главн\w+|хозя\w+|царь|король|шеф|директор|лидер)",
    re.IGNORECASE,
)

# ---------- Quiz ----------
# (подсказка/фраза, [варианты ответа в нижнем регистре])
QUIZ = [
    ("«Война никогда не меняется».", ["fallout", "фоллаут", "фоллач"]),
    ("«Торт — это ложь».", ["portal", "портал", "portal 2", "портал 2"]),
    ("«Эй, ты. Ты наконец проснулся».", ["skyrim", "скайрим", "the elder scrolls v skyrim", "tes 5"]),
    ("«Раньше я был искателем приключений, как и ты, пока не получил стрелу в колено».", ["skyrim", "скайрим"]),
    ("«Не могли бы вы любезно...» — фраза, после которой игрок понимает, что им управляют.", ["bioshock", "биошок"]),
    ("«Ничто не истинно, всё дозволено».", ["assassin's creed", "assassins creed", "ассасин", "ассасин крид", "ac"]),
    ("«Проснись, самурай. У нас есть город, который надо сжечь».", ["cyberpunk", "cyberpunk 2077", "киберпанк", "киберпанк 2077"]),
    ("«Прими солнце!» — и пожалуйста, не падай с обрыва.", ["dark souls", "дарк соулс", "дарк соулз", "темные души", "тёмные души"]),
    ("«Рассвет и свет, мистер Фримен». Какая это игра?", ["half-life", "half life", "халф лайф", "халф-лайф", "half-life 2", "халф лайф 2"]),
    ("Игра про ведьмака Геральта, где есть карточная игра Гвинт.", ["witcher", "the witcher 3", "ведьмак", "ведьмак 3"]),
    ("Игра про инспектора-алкоголика с амнезией и мозговыми шутками, где навыки спорят в голове.", ["disco elysium", "диско элизиум"]),
    ("«Я Шепард, и это моя любимая лавка на Цитадели».", ["mass effect", "масс эффект"]),
    ("Игра про Джоэла и Элли, в которой грибы — это очень плохо.", ["the last of us", "last of us", "ласт оф ас", "одни из нас"]),
    ("Игра про банду Датча ван дер Линде и ковбоя Артура Моргана.", ["red dead redemption 2", "rdr2", "rdr 2", "рдр2", "рдр 2", "red dead 2"]),
    ("Игра, где GLaDOS обещает тебе тестирование и торт.", ["portal", "портал", "portal 2", "портал 2"]),
    ("Игра, где нужно построить маяк, спуститься в Восторг и не доверять Атласу.", ["bioshock", "биошок"]),
    ("Игра, где главный герой — безмолвный физик с ломом.", ["half-life", "half life", "халф лайф", "халф-лайф"]),
    ("Игра, где «Стой, преступник!» говорит каждый второй стражник.", ["skyrim", "скайрим", "oblivion", "обливион"]),
    ("Игра про туманный город, где страшные монстры с пирамидой на голове.", ["silent hill", "silent hill 2", "сайлент хилл"]),
    ("Игра про выжившего в бункере, где «Вы вышли из убежища №101».", ["fallout 3", "fallout", "фоллаут 3", "фоллаут"]),
    ("Игра про сталкера-одиночку в Зоне и про артефакты.", ["s.t.a.l.k.e.r", "stalker", "сталкер", "s.t.a.l.k.e.r.", "сталкер тень чернобыля"]),
    ("Постъядерная игра про курьера, которому прострелили голову, и казино «Лаки 38».", ["fallout: new vegas", "fallout new vegas", "new vegas", "нью вегас", "нью-вегас"]),
    ("Игра, где «ты умер» — это главный слоган и боссов ты побеждаешь с 20-й попытки.", ["elden ring", "dark souls", "sekiro", "bloodborne", "элден ринг", "дарк соулс", "секиро"]),
    ("Игра, где можно пройти всех, никого не убив, а скелет Санс любит плохие каламбуры.", ["undertale", "андертейл"]),
    ("Игра про Корво Аттано, который мстит за императрицу в чумном городе Дануолл.", ["dishonored", "дисхонорд"]),
]

# Лидерборд в JSON
SCORES_FILE = Path(os.getenv("SCORES_FILE", "scores.json"))
scores: dict[str, dict[str, int]] = {}
if SCORES_FILE.exists():
    scores = json.loads(SCORES_FILE.read_text("utf-8"))

# ---------- «Монетки Steam» (очки) ----------
COINS_FILE = Path(os.getenv("COINS_FILE", "coins.json"))
COOLDOWN_SEC = 3 * 60 * 60  # раз в 3 часа
COIN_TRIGGER_RE = re.compile(r"(?<![а-яё])(сосал|обоссал)(?![а-яё])", re.IGNORECASE)
# chat_id -> user_id -> {"name": str, "coins": int, "last": float}
coins: dict[str, dict[str, dict]] = {}
if COINS_FILE.exists():
    coins = json.loads(COINS_FILE.read_text("utf-8"))


def save_coins() -> None:
    COINS_FILE.write_text(json.dumps(coins, ensure_ascii=False), "utf-8")


def fmt_wait(sec: int) -> str:
    h, rem = divmod(sec, 3600)
    m = rem // 60
    return f"{h} ч {m} мин" if h else f"{m} мин"


# chat_id -> {"answers": [...], "question": str, "hints": int}
active_quiz: dict[int, dict] = {}


def save_scores() -> None:
    SCORES_FILE.write_text(json.dumps(scores, ensure_ascii=False), "utf-8")


def norm(s: str) -> str:
    return re.sub(r"[^a-zа-яё0-9 ]", "", s.lower().replace("ё", "е")).strip()


async def ask_ai(user_text: str, who: str) -> str:
    resp = await ai.messages.create(
        model=AI_MODEL,
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"{who}: {user_text}"}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip() or "..."


async def new_quiz_round(message: Message) -> None:
    question, answers = random.choice(QUIZ)
    active_quiz[message.chat.id] = {"answers": [norm(a) for a in answers], "question": question, "hints": 0}
    await message.answer(
        f"🎮 Викторина! Что это за игра?\n\n{question}\n\n"
        "Отвечай просто сообщением в чат. /hint — подсказка, /skip — пропустить."
    )


@dp.message(Command("start", "help"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я игровой бот 🎮\n"
        "• Отвечаю цитатами и мемами из игр Steam (упомяни меня или ответь на моё сообщение)\n"
        "• /quiz — викторина «угадай игру»\n"
        "• Напиши «сосал» или «обоссал» — раз в 3 часа получишь 10–100 монеток Steam 🪙\n"
        "• /top — топ-5 по монеткам, /balance — твой баланс\n"
        "• /quiztop — топ-5 викторины\n"
        "• Спроси «кто папочка?» — и узнаешь правду 😎"
    )


@dp.message(Command("quiz"))
async def cmd_quiz(message: Message):
    await new_quiz_round(message)


@dp.message(Command("skip"))
async def cmd_skip(message: Message):
    q = active_quiz.pop(message.chat.id, None)
    if not q:
        return await message.answer("Сейчас нет активной викторины. Жми /quiz")
    await message.answer(f"Пропускаем. Ответ: {q['answers'][0].title()}")
    await new_quiz_round(message)


@dp.message(Command("hint"))
async def cmd_hint(message: Message):
    q = active_quiz.get(message.chat.id)
    if not q:
        return await message.answer("Сейчас нет активной викторины. Жми /quiz")
    ans = q["answers"][0]
    q["hints"] += 1
    shown = ans[: q["hints"]] + "…"
    await message.answer(f"💡 Начинается на: {shown} (длина: {len(ans)} симв.)")


@dp.message(Command("top"))
async def cmd_top(message: Message):
    chat_coins = coins.get(str(message.chat.id), {})
    if not chat_coins:
        return await message.answer("Таблица пуста. Напиши «сосал» или «обоссал», чтобы получить монетки!")
    top = sorted(chat_coins.values(), key=lambda u: -u["coins"])[:5]
    medals = ["🥇", "🥈", "🥉", "4.", "5."]
    lines = [f"{medals[i]} {u['name']} — {u['coins']} 🪙" for i, u in enumerate(top)]
    await message.answer("🏆 Топ-5 по монеткам Steam:\n" + "\n".join(lines))


@dp.message(Command("quiztop"))
async def cmd_quiztop(message: Message):
    chat_scores = scores.get(str(message.chat.id), {})
    if not chat_scores:
        return await message.answer("Пока никто не угадал. Начни с /quiz!")
    top = sorted(chat_scores.items(), key=lambda x: -x[1])[:5]
    lines = [f"{i}. {name} — {pts}" for i, (name, pts) in enumerate(top, 1)]
    await message.answer("🧠 Топ-5 викторины:\n" + "\n".join(lines))


@dp.message(Command("balance"))
async def cmd_balance(message: Message):
    u = coins.get(str(message.chat.id), {}).get(str(message.from_user.id))
    await message.answer(f"У тебя {u['coins'] if u else 0} 🪙")


@dp.message(F.text)
async def on_text(message: Message):
    text = message.text or ""
    if text.startswith("/"):
        return

    # 1) Прикол «кто папочка / босс» — всегда первым
    if BOSS_RE.search(text):
        return await message.reply(BOSS)

    # 1.5) Монетки Steam: «сосал» / «обоссал» раз в 3 часа
    if COIN_TRIGGER_RE.search(text) and message.chat.type != "private":
        chat_coins = coins.setdefault(str(message.chat.id), {})
        user = chat_coins.setdefault(
            str(message.from_user.id),
            {"name": message.from_user.full_name, "coins": 0, "last": 0.0},
        )
        user["name"] = message.from_user.full_name
        wait = int(user["last"] + COOLDOWN_SEC - time.time())
        if wait > 0:
            return await message.reply(f"⏳ Рано! Следующая попытка через {fmt_wait(wait)}.")
        gain = random.randint(10, 100)
        user["coins"] += gain
        user["last"] = time.time()
        save_coins()
        return await message.reply(f"🪙 +{gain} монеток Steam! Всего: {user['coins']}")

    # 2) Проверка ответа в викторине
    q = active_quiz.get(message.chat.id)
    if q:
        guess = norm(text)
        if guess and (guess in q["answers"] or any(len(a) > 3 and a in guess for a in q["answers"])):
            active_quiz.pop(message.chat.id, None)
            name = message.from_user.full_name
            chat_scores = scores.setdefault(str(message.chat.id), {})
            chat_scores[name] = chat_scores.get(name, 0) + 1
            save_scores()
            await message.reply(f"✅ Верно, {name}! +1 очко. Всего: {chat_scores[name]}")
            return await new_quiz_round(message)

    # 3) Нейросеть: упоминание, ответ на сообщение бота, личка или случайная реплика
    me = await bot.me()
    mentioned = f"@{me.username}".lower() in text.lower()
    reply_to_bot = bool(
        message.reply_to_message
        and message.reply_to_message.from_user
        and message.reply_to_message.from_user.id == me.id
    )
    private = message.chat.type == "private"
    random_hit = random.random() < RANDOM_REPLY_CHANCE

    if mentioned or reply_to_bot or private or random_hit:
        clean = re.sub(f"@{me.username}", "", text, flags=re.IGNORECASE).strip() or "привет"
        try:
            answer = await ask_ai(clean, message.from_user.first_name)
        except Exception:
            logging.exception("AI error")
            answer = "Нейросеть ушла в Скайрим, попробуй позже 🏔️"
        await message.reply(answer)


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
