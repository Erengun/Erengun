#!/usr/bin/env python3
"""Community Mangala game played through GitHub Issues.

Board layout (indices into state["pits"]):

        12  11  10   9   8   7          <- Player 2 (top)
    13                           6      <- stores (13 = P2, 6 = P1)
         0   1   2   3   4   5          <- Player 1 (bottom)

Stones travel counter-clockwise: 0 -> 5 -> 6 (P1 store) -> 7 -> 12 -> 13 -> 0.
Each player numbers their own pits 1-6 from their own left, so pit k of
player p is index (p-1)*7 + k-1.

Usage:
    game.py play "<issue title>" "<github user>"   # apply a move from an issue
    game.py render                                 # only re-render README
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(ROOT, "mangala", "state.json")
README = os.path.join(ROOT, "README.md")
REPO = "Erengun/Erengun"
START, END = "<!-- MANGALA:START -->", "<!-- MANGALA:END -->"
STORE = {1: 6, 2: 13}
NAMES = {1: "Player 1 ⬇️ (bottom)", 2: "Player 2 ⬆️ (top)"}


# ----------------------------------------------------------------- rules ---

def new_state():
    pits = [4] * 14
    pits[6] = pits[13] = 0
    return {"pits": pits, "turn": 1, "move": 1, "winner": None,
            "last": None, "history": [], "games_finished": 0}


def side(player):
    base = 0 if player == 1 else 7
    return range(base, base + 6)


def owner(i):
    return 1 if i < 7 else 2


def opposite(i):
    return 12 - i


def apply_move(state, k):
    """Play pit k (1-6) for the player to move. Returns a description."""
    p = state["turn"]
    other = 3 - p
    pits = state["pits"]
    start = (p - 1) * 7 + k - 1
    stones = pits[start]
    if stones == 0:
        raise ValueError("That pit is empty.")

    pits[start] = 0
    i = start
    if stones == 1:                     # a lone stone moves to the next pit
        i = (i + 1) % 14
        pits[i] += 1
    else:                               # first stone goes back into the same pit
        pits[i] += 1
        stones -= 1
        while stones:
            i = (i + 1) % 14
            if i == STORE[other]:       # never sow into the opponent's store
                continue
            pits[i] += 1
            stones -= 1

    state["trace"] = {"from": start, "land": i}
    notes = []
    again = False
    if i == STORE[p]:
        again = True
        notes.append("landed in the store, plays again")
    elif owner(i) == other and pits[i] % 2 == 0:
        got = pits[i]
        pits[i] = 0
        pits[STORE[p]] += got
        notes.append(f"made it even, captured {got}")
    elif owner(i) == p and pits[i] == 1:
        # Wikipedia: the landing stone and the opposite pit both go to the
        # store, even if the opposite pit is empty.
        got = pits[opposite(i)] + 1
        pits[i] = pits[opposite(i)] = 0
        pits[STORE[p]] += got
        notes.append(f"landed in an empty pit, captured {got}")

    # Game end: whoever runs out of stones first also takes the other side's.
    for q in (p, other):
        if sum(pits[j] for j in side(q)) == 0:
            rest = sum(pits[j] for j in side(3 - q))
            for j in side(3 - q):
                pits[j] = 0
            pits[STORE[q]] += rest
            notes.append(f"Player {q} cleared their side"
                         f" and took the remaining {rest}")
            a, b = pits[6], pits[13]
            state["winner"] = 0 if a == b else (1 if a > b else 2)
            again = False
            break

    if not again:
        state["turn"] = other
    return "; ".join(notes)


# ------------------------------------------------------------- rendering ---

def issue_link(title):
    from urllib.parse import quote
    body = quote("Just press **Submit new issue**. You don't need to type "
                 "anything. A bot plays your move and updates the README "
                 "within a minute.")
    return (f"https://github.com/{REPO}/issues/new?"
            f"title={quote(title)}&body={body}")


def preview(state, i):
    """What playing pit i would do: (short hint, sentence for the tooltip)."""
    import copy
    s = copy.deepcopy(state)
    p = s["turn"]
    before = s["pits"][STORE[p]]
    notes = apply_move(s, i - (p - 1) * 7 + 1)
    gain = s["pits"][STORE[p]] - before
    again = s["winner"] is None and s["turn"] == p
    captured = "captured" in notes
    short, long = [], []
    if gain:
        short.append(f"+{gain}")
        long.append(f"puts {gain} stone{'s' if gain > 1 else ''} in your store")
    if captured:
        long.append("captures")
    if again:
        short.append("↻")
        long.append("you go again")
    if s["winner"] is not None:
        short.append("🏁")
        long.append("ends the game")
    if not short:
        return "·", "no stones for your store"
    return " ".join(short), ", ".join(long)


def last_mark(state, i):
    """'land' if the last stone of the previous move ended in index i,
    'from' if i is the pit that was played, else None.  Old states without
    last["from"] / last["land"] get no highlight."""
    last = state.get("last") or {}
    if last.get("land") == i:
        return "land"
    if last.get("from") == i:
        return "from"
    return None


def pit_image(state, i):
    """File name for pit i: pit-N[-from|-land][-on].svg"""
    n = state["pits"][i]
    playable = (state["winner"] is None and owner(i) == state["turn"]
                and n > 0)
    mark = last_mark(state, i)
    return (f"pit-{n}{'-' + mark if mark else ''}"
            f"{'-on' if playable else ''}.svg")


def store_image(state, p):
    """File name for player p's store: store-N[-land].svg"""
    i = STORE[p]
    land = last_mark(state, i) == "land"
    return f"store-{state['pits'][i]}{'-land' if land else ''}.svg"


def pit_cell(state, i):
    n = state["pits"][i]
    p = owner(i)
    k = i - (p - 1) * 7 + 1
    playable = state["winner"] is None and p == state["turn"] and n > 0
    img = f"mangala/img/{pit_image(state, i)}"
    href = (issue_link(f"mangala|move {state['move']}|p{p}|{k}")
            if playable else "#mangala")
    alt = f"Player {p} pit {k}: {n} stones"
    if playable:
        alt += f". Play it: {preview(state, i)[1]}"
    return (f'<td align="center"><a href="{href}">'
            f'<img src="{img}" width="64" alt="{alt}" title="{alt}"></a></td>')


def store_cell(state, p):
    n = state["pits"][STORE[p]]
    alt = f"Player {p} store: {n} stones"
    return (f'<td rowspan="2" align="center"><a href="#mangala">'
            f'<img src="mangala/img/{store_image(state, p)}" width="64" alt="{alt}" '
            f'title="{alt}"></a></td>')


def render(state):
    top_idx, bottom_idx = range(12, 6, -1), range(0, 6)
    top = "".join(pit_cell(state, i) for i in top_idx)
    bottom = "".join(pit_cell(state, i) for i in bottom_idx)
    live = state["winner"] is None

    def label(p):
        where = "store on the left" if p == 2 else "store on the right"
        arrow = "⬆️" if p == 2 else "⬇️"
        if live and state["turn"] == p:
            text = f"▶ <b>Player {p}</b> {arrow} to move · {where}"
        else:
            text = f"Player {p} {arrow} · {where}"
        return f'<tr><td colspan="8" align="center"><sub>{text}</sub></td></tr>\n'

    def hints(idx):
        cells = "".join(
            f'<td align="center"><sub><b>{preview(state, i)[0]}</b></sub></td>'
            if state["pits"][i] else '<td></td>'
            for i in idx)
        return f'<tr><td></td>{cells}<td></td></tr>\n'

    p2_hints = hints(top_idx) if live and state["turn"] == 2 else ""
    p1_hints = hints(bottom_idx) if live and state["turn"] == 1 else ""
    board = (
        '<table align="center">\n'
        + label(2) + p2_hints
        + f'<tr>{store_cell(state, 2)}{top}{store_cell(state, 1)}</tr>\n'
        + f'<tr>{bottom}</tr>\n'
        + p1_hints + label(1)
        + '</table>'
    )

    if state["winner"] is None:
        status = (f"<b>Move {state['move']}: {NAMES[state['turn']]} to play.</b><br>"
                  "<sub>Under each glowing pit: stones it adds to your store,"
                  " <b>↻</b> = you go again, <b>·</b> = nothing for your store.</sub>")
    else:
        w = state["winner"]
        result = "It's a draw!" if w == 0 else f"🏆 <b>{NAMES[w]} wins!</b>"
        status = (f"{result} ({state['pits'][6]} vs {state['pits'][13]})<br>"
                  f"<a href=\"{issue_link('mangala|new')}\"><b>▶ Start a new game</b></a>")

    last = state.get("last")
    last_line = ""
    if last:
        last_line = (f"\n<p align=\"center\"><sub>Last move (marked on the board): @{last['user']} "
                     f"played Player {last['player']} pit {last['pit']}"
                     f"{' (' + last['notes'] + ')' if last['notes'] else ''}"
                     f"</sub></p>\n")

    rows = "\n".join(
        f"| {h['move']} | @{h['user']} | P{h['player']} | {h['pit']} | "
        f"{h['notes'] or '-'} |"
        for h in reversed(state["history"][-5:])
    ) or "| - | - | - | - | - |"

    return f"""{START}
<a id="mangala"></a>
### Did you know a README can be alive? Try Mangala 👇

<p align="center">This is a real game of <a href="https://tr.wikipedia.org/wiki/Mangala">Mangala</a>, the Turkish stone game, shared by everyone who visits this page.<br>
<sub>Click a glowing pit to make your move. It opens an issue; hit <b>Submit</b> and a GitHub Action plays it and updates the board for the next visitor.</sub></p>

{board}

<p align="center">{status}</p>
{last_line}
<p align="center"><sub>
1️⃣ Click a glowing pit: its stones are dropped one by one into the next pits, counter-clockwise.<br>
2️⃣ Last stone in <b>your store</b>? You go again.<br>
3️⃣ Last stone makes an opponent's pit <b>even</b>, or lands in an <b>empty pit on your side</b>? You capture.
</sub></p>

<details>
<summary>Full rules</summary>

- Each pit starts with 4 stones. Pits are numbered 1 to 6 from each player's own left. Stones move counter-clockwise.
- Pick up every stone in one of your pits. Drop the first back into the same pit, then one into each pit after it. A pit holding a single stone just moves it to the next pit.
- Your own store gets a stone when you pass it; the opponent's store is skipped.
- **Last stone in your store**: you play again.
- **Last stone makes an opponent's pit even**: you capture every stone in it.
- **Last stone lands in an empty pit on your side**: you capture it plus everything in the pit opposite.
- When one side runs out of stones, the game ends and that player also takes all stones left on the other side. Most stones in the store wins.

</details>

<details>
<summary>Recent moves</summary>

| # | Player | Side | Pit | Result |
|---|---|---|---|---|
{rows}

</details>
{END}"""


def write_readme(state):
    with open(README, encoding="utf-8") as f:
        text = f.read()
    block = render(state)
    if START in text and END in text:
        pre, rest = text.split(START, 1)
        _, post = rest.split(END, 1)
        text = pre + block + post
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


# ------------------------------------------------------------------ main ---

def load():
    if not os.path.exists(STATE_FILE):
        return new_state()
    with open(STATE_FILE, encoding="utf-8") as f:
        return json.load(f)


def save(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def play(title, user):
    """Returns (ok, message). Raises nothing for bad input."""
    state = load()
    title = title.strip()

    if title == "mangala|new":
        if state["winner"] is None and user != REPO.split("/")[0]:
            return False, "A game is still in progress. Only finished games can be restarted."
        finished = state.get("games_finished", 0) + (state["winner"] is not None)
        state = new_state()
        state["games_finished"] = finished
        save(state)
        write_readme(state)
        return True, "Started a new game. Player 1 moves first."

    m = re.fullmatch(r"mangala\|move (\d+)\|p([12])\|([1-6])", title)
    if not m:
        return False, "I couldn't read that move. Use the links in the README."
    move, p, k = int(m[1]), int(m[2]), int(m[3])
    if state["winner"] is not None:
        return False, "This game is over. Use the **Start a new game** link."
    if move != state["move"] or p != state["turn"]:
        return False, ("Someone moved before you, so that link is out of date. "
                       "Refresh the README and try again.")
    try:
        notes = apply_move(state, k)
    except ValueError as e:
        return False, str(e)

    trace = state.pop("trace", {})
    entry = {"move": move, "user": user, "player": p, "pit": k, "notes": notes,
             "from": trace.get("from"), "land": trace.get("land"),
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    state["history"].append(entry)
    state["last"] = entry
    state["move"] += 1
    save(state)
    write_readme(state)

    msg = f"Played Player {p}, pit {k}."
    if notes:
        msg += f" ({notes})"
    if state["winner"] is not None:
        msg += " That ended the game!"
    else:
        msg += f" Next up: {NAMES[state['turn']]}."
    return True, msg


if __name__ == "__main__":
    if sys.argv[1:2] == ["render"]:
        s = load()
        save(s)
        write_readme(s)
    elif sys.argv[1:2] == ["play"]:
        ok, msg = play(sys.argv[2], sys.argv[3])
        print(msg)
        sys.exit(0 if ok else 3)   # 3 = move rejected, nothing written
    else:
        sys.exit(__doc__)
