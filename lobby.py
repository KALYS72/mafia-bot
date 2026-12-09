"""
lobby.py — набор игроков и раздача ролей.

Команды:
  /start      (в личке)  — чтобы бот мог писать игроку
  /newgame    (в группе) — открыть набор
  /startgame  (в группе) — раздать роли и начать
  /stop       (в группе) — остановить игру
"""
import random

from telebot import types

from common import bot, game, MIN_PLAYERS, reset_game, send_private, name
from roles import ROLES, ROLE_ORDER, DEFAULT_ROLE
import night  # пишем именно "import night", а НЕ "from night import ..."


@bot.message_handler(commands=["start"], chat_types=["private"])
def start_private(message):
    bot.send_message(message.chat.id, "Привет! Теперь я смогу прислать тебе роль. Возвращайся в группу 🙂")


@bot.message_handler(commands=["newgame"], chat_types=["group", "supergroup"])
def new_game(message):
    if game["phase"] != "none":
        bot.reply_to(message, "Игра уже идёт. Остановить: /stop")
        return

    reset_game()
    game["phase"] = "lobby"
    game["chat_id"] = message.chat.id

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Присоединиться ✋", callback_data="join"))
    bot.send_message(
        message.chat.id,
        "🎲 Набор в Мафию!\n"
        "1) Напишите боту в личку /start (один раз).\n"
        "2) Нажмите кнопку ниже.\n"
        f"Когда наберётся {MIN_PLAYERS}+ игроков — /startgame",
        reply_markup=markup,
    )


@bot.callback_query_handler(func=lambda call: call.data == "join")
def join(call):
    if game["phase"] != "lobby" or call.message.chat.id != game["chat_id"]:
        bot.answer_callback_query(call.id, "Набор закрыт")
        return

    uid = call.from_user.id
    if uid in game["players"]:
        bot.answer_callback_query(call.id, "Ты уже в игре")
        return

    game["players"][uid] = {"name": call.from_user.first_name, "role": None, "alive": True}
    bot.answer_callback_query(call.id, "Ты в игре!")
    bot.send_message(game["chat_id"], f"✋ {call.from_user.first_name} в игре. Всего: {len(game['players'])}")


@bot.message_handler(commands=["startgame"], chat_types=["group", "supergroup"])
def start_game(message):
    if game["phase"] != "lobby" or message.chat.id != game["chat_id"]:
        bot.reply_to(message, "Сначала /newgame")
        return
    if len(game["players"]) < MIN_PLAYERS:
        bot.reply_to(message, f"Мало игроков: {len(game['players'])} из {MIN_PLAYERS}")
        return

    give_roles()

    # Отправляем каждому его роль в личку
    failed = []
    for uid, player in game["players"].items():
        r = ROLES[player["role"]]
        text = f"Твоя роль: {r['name']}\n{r['info']}"
        if not send_private(uid, text):
            failed.append(name(uid))

    if failed:
        bot.reply_to(
            message,
            "Не могу написать в личку: " + ", ".join(failed) +
            "\nОткройте бота в личке, нажмите Start и снова /startgame",
        )
        return

    bot.send_message(game["chat_id"], "🃏 Роли розданы в личку. Игра начинается!")
    night.start_night()


def give_roles():
    ids = list(game["players"])
    random.shuffle(ids)
    # Первые игроки получают роли из ROLE_ORDER, остальные — DEFAULT_ROLE (см. roles.py)
    for i, uid in enumerate(ids):
        game["players"][uid]["role"] = ROLE_ORDER[i] if i < len(ROLE_ORDER) else DEFAULT_ROLE


@bot.message_handler(commands=["stop"], chat_types=["group", "supergroup"])
def stop(message):
    reset_game()
    bot.send_message(message.chat.id, "⛔ Игра остановлена. Новая: /newgame")
