import os
import json
import logging
from typing import Dict, List, Optional

import pandas as pd
from aiogram import Bot, Dispatcher, Router
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from dotenv import load_dotenv

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Загрузка переменных окружения
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("Укажите BOT_TOKEN в файле .env")

FAVORITES_FILE = "favorites.json"
DATA_FILE = "imdb_top_1000.csv"

# Загрузка данных из CSV
try:
    df = pd.read_csv(DATA_FILE)
    df['IMDB_Rating'] = pd.to_numeric(df['IMDB_Rating'], errors='coerce')
    df = df.dropna(subset=['Series_Title', 'IMDB_Rating'])
    logging.info(f"Загружено {len(df)} фильмов из {DATA_FILE}")
except Exception as e:
    logging.error(f"Ошибка загрузки данных: {e}")
    raise SystemExit("Не удалось загрузить imdb_top_1000.csv")

# Загрузка избранного из JSON
def load_favorites() -> Dict[int, List[str]]:
    if os.path.exists(FAVORITES_FILE):
        try:
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}
    return {}

def save_favorites(fav: Dict[int, List[str]]) -> None:
    try:
        with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
            json.dump(fav, f, ensure_ascii=False, indent=4)
    except IOError as e:
        logging.error(f"Ошибка сохранения избранного: {e}")

favorites = load_favorites()

# Инициализация aiogram
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()

# === ГЛОБАЛЬНОЕ СОСТОЯНИЕ ДЛЯ ОЖИДАНИЯ ВВОДА ===
user_state = {}

# === ФУНКЦИИ РАБОТЫ С ДАННЫМИ ===
def find_movie(title: str) -> Optional[Dict]:
    result = df[df['Series_Title'].str.contains(title, case=False, na=False)]
    if not result.empty:
        movie = result.iloc[0]
        return {
            'title': movie['Series_Title'],
            'year': str(movie['Released_Year']),
            'rating': float(movie['IMDB_Rating']),
            'overview': str(movie['Overview']) if pd.notna(movie['Overview']) else "Описание отсутствует.",
            'genre': str(movie['Genre']) if pd.notna(movie['Genre']) else "Не указан"
        }
    return None

def get_top_movies() -> List[Dict]:
    top = df.nlargest(10, 'IMDB_Rating')
    return [
        {
            'title': row['Series_Title'],
            'year': str(row['Released_Year']),
            'rating': float(row['IMDB_Rating'])
        }
        for _, row in top.iterrows()
    ]

# === ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ: ОСНОВНАЯ КЛАВИАТУРА ===
def get_main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Найти фильм"), KeyboardButton(text="🏆 Топ-10 фильмов")],
            [KeyboardButton(text="❤️ Добавить в избранное"), KeyboardButton(text="📁 Моё избранное")]
        ],
        resize_keyboard=True,
        one_time_keyboard=False
    )

# === КОМАНДА /start ===
@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🎬 Привет! Я бот для поиска фильмов по базе IMDb Top 1000.\n"
        "Выберите действие ниже:",
        reply_markup=get_main_keyboard()
    )

# === ОБРАБОТКА НАЖАТИЯ КНОПОК ===
@router.message()
async def handle_buttons(message: Message):
    user_id = message.from_user.id
    text = message.text.strip()

    if text == "🔍 Найти фильм":
        user_state[user_id] = "awaiting_search"
        await message.answer("Введите название фильма для поиска:")
        return

    elif text == "🏆 Топ-10 фильмов":
        movies = get_top_movies()
        if not movies:
            await message.answer("Не удалось загрузить топ фильмов.")
            return
        text_resp = "🏆 Топ-10 фильмов по рейтингу IMDb:\n\n"
        for i, movie in enumerate(movies, 1):
            text_resp += f"{i}. {movie['title']} ({movie['year']}) — ⭐{movie['rating']}\n"
        await message.answer(text_resp)
        return

    elif text == "❤️ Добавить в избранное":
        user_state[user_id] = "awaiting_addfav"
        await message.answer("Введите название фильма, чтобы добавить в избранное:")
        return

    elif text == "📁 Моё избранное":
        user_fav = favorites.get(user_id, [])
        if not user_fav:
            await message.answer("Ваше избранное пусто.")
            return
        fav_text = "❤️ Ваше избранное:\n\n" + "\n".join(f"• {title}" for title in user_fav)
        await message.answer(fav_text)
        return

    # Обработка ввода после запроса
    if user_id in user_state:
        state = user_state[user_id]
        if state == "awaiting_search":
            movie = find_movie(text)
            if not movie:
                await message.answer("Фильм не найден. Попробуйте другое название.")
            else:
                resp = (
                    f"🎥 <b>{movie['title']} ({movie['year']})</b>\n"
                    f"⭐ Рейтинг: {movie['rating']}/10\n"
                    f"🎭 Жанр: {movie['genre']}\n\n"
                    f"{movie['overview'][:500]}{'...' if len(movie['overview']) > 500 else ''}"
                )
                await message.answer(resp, parse_mode="HTML")
            del user_state[user_id]
            return

        elif state == "awaiting_addfav":
            if not find_movie(text):
                await message.answer("Фильм не найден.")
            else:
                if user_id not in favorites:
                    favorites[user_id] = []
                if text not in favorites[user_id]:
                    favorites[user_id].append(text)
                    save_favorites(favorites)
                    await message.answer(f"✅ «{text}» добавлен в избранное!")
                else:
                    await message.answer(f"«{text}» уже в избранном.")
            del user_state[user_id]
            return

    # Если ничего не подошло
    await message.answer("Нажмите кнопку на клавиатуре или введите /start для начала.")

# Запуск бота
async def main():
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())