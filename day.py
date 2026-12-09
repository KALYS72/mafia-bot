"""
day.py — день.

В группе появляются кнопки с живыми игроками.
Каждый живой голосует (можно передумать, пока не проголосовали все).
Когда проголосовали все — у кого больше голосов, тот выбывает.
Ничья — никто не выбывает.
"""
from common import bot, game, alive_players, name, role, role_name, players_keyboard, parse_button
import night  # пишем "import night", а НЕ "from night import ..."
import win


def start_day():
    game["phase"] = "day"
    game["votes"] = {}

    alive_list = "\n".join("• " + name(uid) for uid in alive_players())
    msg = bot.send_message(
        game["chat_id"],
        f"🗣 Обсуждайте, кто мафия!\nЖивые:\n{alive_list}\n\nГолосуйте, кого выгнать:",
        reply_markup=players_keyboard("vote"),
    )
    game["vote_msg_id"] = msg.message_id


@bot.callback_query_handler(func=lambda call: call.data.startswith("vote:"))
def on_vote(call):
    uid = call.from_user.id
    _, target = parse_button(call)

    if game["phase"] != "day" or uid not in alive_players():
        bot.answer_callback_query(call.id, "Ты сейчас не голосуешь")
        return
    if target == uid:
        bot.answer_callback_query(call.id, "За себя нельзя 🙃")
        return

    bot.answer_callback_query(call.id, "Голос принят")
    add_vote(uid, target)


def add_vote(uid, target):
    game["votes"][uid] = target
    bot.send_message(game["chat_id"], f"🗳 {name(uid)} → {name(target)}")

    if len(game["votes"]) == len(alive_players()):
        finish_day()


def finish_day():
    if game["phase"] != "day":
        return

    # Убираем кнопки голосования
    try:
        bot.edit_message_reply_markup(game["chat_id"], game["vote_msg_id"], reply_markup=None)
    except Exception:
        pass

    # Считаем голоса: {кого: сколько}
    counts = {}
    for target in game["votes"].values():
        counts[target] = counts.get(target, 0) + 1

    max_votes = max(counts.values())
    leaders = [t for t, c in counts.items() if c == max_votes]

    if len(leaders) > 1:
        bot.send_message(game["chat_id"], "⚖️ Ничья — никто не выбывает.")
    else:
        out = leaders[0]
        game["players"][out]["alive"] = False
        bot.send_message(
            game["chat_id"],
            f"🚪 Город выгнал {name(out)} ({max_votes} голос.). Это был(а): {role_name(role(out))}",
        )

    if win.check_and_finish():
        return
    night.start_night()
