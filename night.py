"""
night.py — ночь.

Каждая роль, у которой в roles.py есть night_action, получает в личку кнопки с игроками.
Когда ВСЕ такие игроки нажали кнопку — наступает утро.
"""
from common import bot, game, alive_players, name, role, team, send_private, players_keyboard, parse_button
from roles import ROLES
import day  # пишем "import day", а НЕ "from day import ..."
import win

# Действия, которые бот умеет выполнять ночью.
# Новое действие = новая строка здесь + новая ветка в do_action().
KNOWN_ACTIONS = ("kill", "heal", "check")


def night_action(uid):
    """Что игрок делает ночью ("kill", "heal", "check") или None."""
    return ROLES[role(uid)]["night_action"]


def night_actors():
    """Живые игроки, которые ходят ночью."""
    return [uid for uid in alive_players() if night_action(uid) is not None]


def start_night():
    game["phase"] = "night"
    game["round"] += 1
    game["night"] = {"kill": None, "heal": None, "acted": []}
    bot.send_message(game["chat_id"], f"🌙 Ночь {game['round']}. Город засыпает...")

    # Каждому, кто ходит ночью, — кнопки в личку
    for uid in night_actors():
        r = ROLES[role(uid)]
        exclude = None if r["can_target_self"] else uid
        send_private(uid, r["night_question"], players_keyboard(r["night_action"], exclude))


@bot.callback_query_handler(func=lambda call: call.data.split(":")[0] in KNOWN_ACTIONS)
def on_night_button(call):
    uid = call.from_user.id
    action, target = parse_button(call)

    ok = (
        game["phase"] == "night"
        and uid in alive_players()
        and night_action(uid) == action
        and uid not in game["night"]["acted"]
    )
    if not ok:
        bot.answer_callback_query(call.id, "Сейчас нельзя")
        return

    bot.answer_callback_query(call.id, "Принято")
    bot.edit_message_text(f"Ты выбрал(а): {name(target)}", call.message.chat.id, call.message.message_id)
    do_action(uid, action, target)


def do_action(uid, action, target):
    if action == "kill":
        game["night"]["kill"] = target
    elif action == "heal":
        game["night"]["heal"] = target
    elif action == "check":
        result = "МАФИЯ 🔫" if team(target) == "mafia" else "не мафия ✅"
        send_private(uid, f"Проверка: {name(target)} — {result}")

    game["night"]["acted"].append(uid)

    # Все сходили? Наступает утро
    if all(a in game["night"]["acted"] for a in night_actors()):
        finish_night()


def finish_night():
    if game["phase"] != "night":
        return

    kill = game["night"]["kill"]
    heal = game["night"]["heal"]

    if kill is not None and kill != heal:
        game["players"][kill]["alive"] = False
        bot.send_message(game["chat_id"], f"☀️ Утро. Этой ночью убит(а) {name(kill)} 💀")
    else:
        bot.send_message(game["chat_id"], "☀️ Утро. Этой ночью никто не погиб!")

    if win.check_and_finish():
        return
    day.start_day()
