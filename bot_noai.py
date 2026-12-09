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

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"]
BOSS = "@bobrovich228"
RANDOM_REPLY_CHANCE = float(os.getenv("RANDOM_REPLY_CHANCE", "0.03"))

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

# ---------- Реплики из игр (вместо нейросети) ----------
# Ответ на упоминание бота / случайная реплика
GENERIC_PHRASES = [
    "Война никогда не меняется. А вот твой FPS — запросто. ⚙️ (Fallout)",
    "Торт — это ложь. 🎂 (Portal)",
    "Раньше я был искателем приключений, как ты. Потом мне прилетело в колено. 🏹 (Skyrim)",
    "Хэй, ты. Ты наконец проснулся. 🛶 (Skyrim)",
    "Будь добр, закрой Steam и выйди на улицу. (BioShock-style) 🌊",
    "Ничто не истинно, всё дозволено. Даже купить игру на распродаже за 99 рублей. 🦅 (Assassin's Creed)",
    "Проснись, самурай. У нас есть дейлики. 🌆 (Cyberpunk 2077)",
    "Хвала солнцу! ☀️ (Dark Souls)",
    "Ты умер. 💀 (Dark Souls)",
    "Присядь у костра, путник. Отдохни. 🔥",
    "Геральт, это не игра, это твоя жизнь... Ладно, это Gwent. 🃏 (The Witcher 3)",
    "Хватит ходить кругами — сохраняйся перед боссом. 💾",
    "Я Шепард, и это мой любимый бот в чате. 🚀 (Mass Effect)",
    "Свет мой, зеркальце, скажи... Ой, это не та игра. 🪞",
    "Лежит пять минут — не мёртвый, а в режиме «лут лежит». 📦",
    "Гордон Фримен, проснись и иди чини реактор. 🔧 (Half-Life)",
    "Закончил сюжетку — иди за платиной. 🏆",
    "Выбор сделан. Последствия будут через 20 часов. 🎭 (Telltale / Mass Effect)",
    "Стой, преступник! Ты нарушил закон! Заплати штраф или в тюрьму. 🛡️ (Skyrim)",
    "Я бы отдал тебе квест, но у меня закончились слоты в журнале. 📜",
]

# Реакция на ключевые слова в чате: (regex, [ответы])
KEYWORD_REPLIES = [
    (re.compile(r"скайрим|skyrim|довакин", re.I), [
        "Хэй, ты. Ты наконец проснулся. 🛶",
        "Я бы пошёл с тобой, но у меня колено. Стрела. 🏹",
        "Опять сыр из Вайтрана? 🧀",
    ]),
    (re.compile(r"фоллаут|fallout|убежище", re.I), [
        "Война никогда не меняется. ☢️",
        "Не забудь пострелять в V.A.T.S., пустошь ждёт. 🎯",
        "Ещё одна пачка крышек — ещё один шаг к ядерной зиме. 🍾",
    ]),
    (re.compile(r"портал|portal|глэдос|glados|торт", re.I), [
        "Торт — это ложь. 🎂",
        "Это была не моя вина. Просто тест. 🔬",
        "Поздравляю! Ты прошёл тест. Сам кубик ты не получишь. 🟦",
    ]),
    (re.compile(r"ведьмак|witcher|геральт|гвинт", re.I), [
        "Эх, Геральт... Пора снова в Гвинт. 🃏",
        "Зло есть зло. Меньшее, большее — всё равно зло. 🗡️",
        "Плотва застряла на крыше. Опять. 🐴",
    ]),
    (re.compile(r"дарк\s*соулс|dark\s*souls|элден|elden|сэкиро|sekiro", re.I), [
        "Ты умер. 💀",
        "Хвала солнцу! ☀️",
        "Ты не готов... к этому боссу. 🗡️",
    ]),
    (re.compile(r"киберпанк|cyberpunk|джонни", re.I), [
        "Проснись, самурай. У нас есть город, который надо сжечь. 🌆",
        "Ты выглядишь как после ночи в «Афтерлайф». 🍸",
    ]),
    (re.compile(r"half[- ]?life|халф[- ]?лайф|фримен|халфа", re.I), [
        "Третьей части не будет — чтобы ты не страдал. 🔧",
        "Рассвет и свет, мистер Фримен. 🪓",
    ]),
    (re.compile(r"биошок|bioshock|восторг", re.I), [
        "Не могли бы вы любезно... нажать «Принять квест»? 🌊",
        "Человек выбирает, раб подчиняется. 🏙️",
    ]),
    (re.compile(r"гта|gta|рдр|rdr|red dead|артур", re.I), [
        "Я не плох, я просто... хороший парень с плохими решениями. 🤠",
        "Дальше только запад. Ну или Сен-Дени. 🚂",
    ]),
    (re.compile(r"стим|steam|распродаж|скидк", re.I), [
        "Распродажа? Мой кошелёк уже кричит. 💸",
        "Бэклог — это не проблема, это хобби. 📚",
    ]),
]

# ---------- "Кто папочка / босс" ----------
BOSS_RE = re.compile(
    r"\bкто\s+(здесь\s+|тут\s+|у\s+нас\s+)?"
    r"(папочк\w*|папик\w*|папа|батя|босс\w*|бос\b|главн\w+|хозя\w+|царь|король|шеф|директор|лидер)",
    re.IGNORECASE,
)

# ---------- Quiz ----------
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

SCORES_FILE = Path(os.getenv("SCORES_FILE", "scores.json"))
scores: dict[str, dict[str, int]] = {}
if SCORES_FILE.exists():
    scores = json.loads(SCORES_FILE.read_text("utf-8"))

# ---------- «Монетки Steam» ----------
COINS_FILE = Path(os.getenv("COINS_FILE", "coins.json"))
COOLDOWN_SEC = 3 * 60 * 60  # раз в 3 часа
COIN_TRIGGER_RE = re.compile(r"(?<![а-яё])(сосал|обоссал)(?![а-яё])", re.IGNORECASE)
coins: dict[str, dict[str, dict]] = {}
if COINS_FILE.exists():
    coins = json.loads(COINS_FILE.read_text("utf-8"))

active_quiz: dict[int, dict] = {}


def save_scores() -> None:
    SCORES_FILE.write_text(json.dumps(scores, ensure_ascii=False), "utf-8")


def save_coins() -> None:
    COINS_FILE.write_text(json.dumps(coins, ensure_ascii=False), "utf-8")


def fmt_wait(sec: int) -> str:
    h, rem = divmod(sec, 3600)
    m = rem // 60
    return f"{h} ч {m} мин" if h else f"{m} мин"


def norm(s: str) -> str:
    return re.sub(r"[^a-zа-яё0-9 ]", "", s.lower().replace("ё", "е")).strip()


def pick_reply(text: str) -> str:
    for pattern, replies in KEYWORD_REPLIES:
        if pattern.search(text):
            return random.choice(replies)
    return random.choice(GENERIC_PHRASES)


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
        "• Отвечаю цитатами и мемами из игр Steam (упомяни меня, ответь на моё сообщение или напиши название игры)\n"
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

    # 3) Реплики из игр: упоминание, ответ боту, личка, название игры в тексте или случайно
    me = await bot.me()
    mentioned = f"@{me.username}".lower() in text.lower()
    reply_to_bot = bool(
        message.reply_to_message
        and message.reply_to_message.from_user
        and message.reply_to_message.from_user.id == me.id
    )
    private = message.chat.type == "private"
    keyword_hit = any(p.search(text) for p, _ in KEYWORD_REPLIES) and random.random() < 0.5
    random_hit = random.random() < RANDOM_REPLY_CHANCE

    if mentioned or reply_to_bot or private or keyword_hit or random_hit:
        clean = re.sub(f"@{me.username}", "", text, flags=re.IGNORECASE).strip()
        await message.reply(pick_reply(clean))


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
