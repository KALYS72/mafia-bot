"""
common.py — ОБЩИЙ файл. Здесь живут:
  * bot  — сам бот
  * game — словарь с состоянием игры
  * маленькие помощники, которые нужны всем

Все остальные файлы делают:  from common import bot, game, ...
Меняем этот файл ТОЛЬКО договорившись всей командой!
"""
import os

import telebot
from telebot import types
from telebot.apihelper import ApiTelegramException
from dotenv import load_dotenv

load_dotenv()  # читает файл .env (там лежит токен)

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN or "BotFather" in TOKEN:
    raise SystemExit("Нет токена бота. Открой файл .env и вставь токен от @BotFather после BOT_TOKEN=")

# Сколько игроков нужно для старта (для тестов можно поставить меньше в .env)
MIN_PLAYERS = int(os.getenv("MIN_PLAYERS", "4"))

bot = telebot.TeleBot(TOKEN)


# ---------- Роли ----------
# Сами роли описаны в roles.py. Здесь только удобные функции.

from roles import ROLES, ROLE_ORDER, DEFAULT_ROLE  # noqa: E402

REQUIRED_FIELDS = ["name", "team", "info", "night_action", "night_question", "can_target_self"]
KNOWN_NIGHT_ACTIONS = ["kill", "heal", "check", None]


def check_roles():
    """Проверяет roles.py при запуске, чтобы ошибка была понятной."""
    for key, r in ROLES.items():
        for field in REQUIRED_FIELDS:
            if field not in r:
                raise SystemExit(f'roles.py: у роли "{key}" нет поля "{field}"')
        if r["team"] not in ("mafia", "town"):
            raise SystemExit(f'roles.py: у роли "{key}" team должен быть "mafia" или "town"')
        if r["night_action"] not in KNOWN_NIGHT_ACTIONS:
            raise SystemExit(f'roles.py: у роли "{key}" неизвестное night_action "{r["night_action"]}"')
        if r["night_action"] and not r["night_question"]:
            raise SystemExit(f'roles.py: у роли "{key}" есть night_action, но нет night_question')
    for key in ROLE_ORDER + [DEFAULT_ROLE]:
        if key not in ROLES:
            raise SystemExit(f'roles.py: роль "{key}" есть в ROLE_ORDER/DEFAULT_ROLE, но не описана в ROLES')


check_roles()


def role_name(role_key):
    return ROLES[role_key]["name"]


# ---------- Словарь game ----------

def new_game_dict():
    return {
        "phase": "none",      # "none" — игры нет, "lobby", "night", "day"
        "chat_id": None,      # id группы, где идёт игра
        "players": {},        # user_id -> {"name": "Аня", "role": "mafia", "alive": True}
        "round": 0,           # номер ночи
        "night": {},          # что выбрали ночью: {"kill": id, "heal": id, "acted": [id, ...]}
        "votes": {},          # голосование днём: кто_голосует -> против_кого
        "vote_msg_id": None,  # сообщение с кнопками голосования (чтобы потом убрать кнопки)
    }


game = new_game_dict()


def reset_game():
    # ВАЖНО: нельзя писать  game = new_game_dict()
    # Тогда остальные файлы останутся со СТАРЫМ словарём.
    # Поэтому очищаем тот же самый словарь и наполняем заново.
    game.clear()
    game.update(new_game_dict())


# ---------- Помощники ----------

def alive_players():
    """Список id живых игроков."""
    return [uid for uid, p in game["players"].items() if p["alive"]]


def name(uid):
    return game["players"][uid]["name"]


def role(uid):
    return game["players"][uid]["role"]


def team(uid):
    """Команда игрока: "mafia" или "town"."""
    return ROLES[role(uid)]["team"]


def send_private(uid, text, markup=None):
    """Написать игроку в личку. Возвращает True, если получилось."""
    try:
        bot.send_message(uid, text, reply_markup=markup)
        return True
    except ApiTelegramException:
        # Обычно значит: игрок ни разу не нажимал Start у бота в личке
        return False


# ---------- Картинки сцен ----------
# Картинки лежат в папке images: night.jpg, morning_kill.jpg, morning_safe.jpg,
# day.jpg, win_town.jpg, win_mafia.jpg. Чтобы заменить картинку — положите
# свой файл с тем же именем. Нет файла — бот просто отправит текст.

IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")


def send_scene(scene, text, markup=None):
    """Отправить в группу картинку сцены с подписью (или просто текст, если картинки нет)."""
    path = os.path.join(IMAGES_DIR, scene + ".jpg")
    if os.path.exists(path):
        with open(path, "rb") as photo:
            return bot.send_photo(game["chat_id"], photo, caption=text, reply_markup=markup)
    return bot.send_message(game["chat_id"], text, reply_markup=markup)


def players_keyboard(action, exclude=None):
    """Кнопки со всеми живыми игроками. Нажатие присылает строку вида 'kill:12345'."""
    markup = types.InlineKeyboardMarkup()
    for uid in alive_players():
        if uid != exclude:
            markup.add(types.InlineKeyboardButton(name(uid), callback_data=f"{action}:{uid}"))
    return markup


def parse_button(call):
    """'kill:12345' -> ("kill", 12345)"""
    action, target = call.data.split(":")
    return action, int(target)
