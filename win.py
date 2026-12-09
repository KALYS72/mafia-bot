"""
win.py — проверка победы.

Мирные побеждают, когда мафии не осталось.
Мафия побеждает, когда её столько же или больше, чем всех остальных.
Команда роли ("mafia" или "town") задаётся в roles.py.
"""
from common import game, alive_players, name, team, role_name, reset_game, send_scene


def get_winner():
    """Возвращает "town", "mafia" или None (игра продолжается)."""
    alive = alive_players()
    mafia = len([uid for uid in alive if team(uid) == "mafia"])
    others = len(alive) - mafia

    if mafia == 0:
        return "town"
    if mafia >= others:
        return "mafia"
    return None


def check_and_finish():
    """Если кто-то победил — объявляет итоги и сбрасывает игру. Возвращает True/False."""
    winner = get_winner()
    if winner is None:
        return False

    title = "🎉 Победили мирные!" if winner == "town" else "🔫 Победила мафия!"
    lines = []
    for uid, p in game["players"].items():
        mark = "" if p["alive"] else " 💀"
        lines.append(f"{name(uid)} — {role_name(p['role'])}{mark}")

    scene = "win_town" if winner == "town" else "win_mafia"
    send_scene(scene, title + "\n\nРоли:\n" + "\n".join(lines) + "\n\nЕщё раз: /newgame")
    reset_game()
    return True
