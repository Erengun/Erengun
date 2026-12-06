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
    game.py comment <true|false> <sha> "<message>" # bot reply markdown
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

    before = list(pits)
    steps = [("pick", start, stones)]
    pits[start] = 0
    i = start
    if stones == 1:                     # a lone stone moves to the next pit
        i = (i + 1) % 14
        pits[i] += 1
        steps.append(("drop", i))
    else:                               # first stone goes back into the same pit
        pits[i] += 1
        steps.append(("drop", i))
        stones -= 1
        while stones:
            i = (i + 1) % 14
            if i == STORE[other]:       # never sow into the opponent's store
                continue
            pits[i] += 1
            steps.append(("drop", i))
            stones -= 1

    state["trace"] = {"from": start, "land": i, "before": before,
                      "steps": steps}
    notes = []
    again = False
    if i == STORE[p]:
        again = True
        notes.append("landed in the store, plays again")
    elif owner(i) == other and pits[i] % 2 == 0:
        got = pits[i]
        pits[i] = 0
        pits[STORE[p]] += got
        steps.append(("capture", i, STORE[p], got))
        notes.append(f"made it even, captured {got}")
    elif owner(i) == p and pits[i] == 1:
        # Wikipedia: the landing stone and the opposite pit both go to the
        # store, even if the opposite pit is empty.
        got = pits[opposite(i)] + 1
        steps.append(("capture", i, STORE[p], 1))
        if pits[opposite(i)]:
            steps.append(("capture", opposite(i), STORE[p], pits[opposite(i)]))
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
            if rest:
                steps.append(("sweep", list(side(3 - q)), STORE[q], rest))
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
#
# Static cell art lives in mangala/img/. Anything that depends on the
# position (pits with a preview chip, the whole-board pictures shown on the
# issue form and in bot replies, the last-move replay) is generated per move
# into mangala/frames/ under a content hash, so no browser or GitHub image
# cache can ever show a stale picture.

FRAMES = os.path.join(ROOT, "mangala", "frames")
RAW = f"https://raw.githubusercontent.com/{REPO}"
PROFILE = f"https://github.com/{REPO.split('/')[0]}#mangala"
_used = set()


def art():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gen_images
    return gen_images


def frame(prefix, svg):
    """Write svg to mangala/frames/<prefix>-<hash>.svg; return repo path."""
    import hashlib
    name = f"{prefix}-{hashlib.sha1(svg.encode()).hexdigest()[:12]}.svg"
    os.makedirs(FRAMES, exist_ok=True)
    path = os.path.join(FRAMES, name)
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
    _used.add(name)
    return f"mangala/frames/{name}"


def prune_frames():
    """Drop frames no longer referenced. Bot replies link frames by commit,
    so they keep working after a frame is pruned from main."""
    if not os.path.isdir(FRAMES):
        return
    for name in os.listdir(FRAMES):
        if name not in _used:
            os.remove(os.path.join(FRAMES, name))


def playable(state, i):
    return (state["winner"] is None and owner(i) == state["turn"]
            and state["pits"][i] > 0)


def preview(state, i):
    """What playing pit i would do: (chip text, sentence)."""
    import copy
    s = copy.deepcopy(state)
    p = s["turn"]
    before = s["pits"][STORE[p]]
    notes = apply_move(s, i - (p - 1) * 7 + 1)
    gain = s["pits"][STORE[p]] - before
    again = s["winner"] is None and s["turn"] == p
    short, long = [], []
    if gain:
        short.append(f"+{gain}")
        long.append(f"puts {gain} stone{'s' if gain > 1 else ''} in your store")
    if "captured" in notes:
        long.append("captures")
    if again:
        short.append("↻")
        long.append("you go again")
    if s["winner"] is not None:
        short.append("🏁")
        long.append("ends the game")
    if not short:
        return "·", "nothing for your store"
    return " ".join(short), ", ".join(long)


def last_mark(state, i):
    last = state.get("last") or {}
    if last.get("land") == i:
        return "land"
    if last.get("from") == i:
        return "from"
    return None


def board_args(state):
    idx = range(14)
    return dict(
        pits=list(state["pits"]),
        playable={i for i in idx if i not in STORE.values() and playable(state, i)},
        marks={i: m for i in idx if (m := last_mark(state, i))},
        chips={i: preview(state, i)[0] for i in idx
               if i not in STORE.values() and playable(state, i)},
    )


def issue_link(title, body):
    from urllib.parse import quote
    return (f"https://github.com/{REPO}/issues/new?"
            f"title={quote(title)}&body={quote(body)}")


def move_link(state, i):
    """New-issue link for playing pit i, with a picture of the chosen move."""
    p = owner(i)
    k = i - (p - 1) * 7 + 1
    chip, what = preview(state, i)
    pic = frame("pick", art().board_svg(
        **board_args(state), circle=i,
        caption=f"Player {p}, pit {k}: {what}"))
    body = (f"### 👇 Press **Submit new issue** to play this move\n\n"
            f"![Your move: Player {p} pit {k}]({RAW}/main/{pic})\n\n"
            f"**Player {p}, pit {k}**: {what}.\n\n"
            "A bot plays it in about half a minute and replies here with the "
            "new board, so you can keep playing from this page.")
    return issue_link(f"mangala|move {state['move']}|p{p}|{k}", body)


def cell_img(state, i, base):
    n = state["pits"][i]
    if i in STORE.values():
        land = last_mark(state, i) == "land"
        return f"{base}mangala/img/store-{n}{'-land' if land else ''}.svg"
    mark = last_mark(state, i)
    if playable(state, i):
        chip = preview(state, i)[0]
        return base + frame("pit", art().pit_svg(n, on=True, mark=mark, chip=chip))
    return f"{base}mangala/img/pit-{n}{'-' + mark if mark else ''}.svg"


def board_table(state, base=""):
    """The clickable board. base='' for the README, or an absolute URL
    prefix (pinned to a commit) for bot replies."""
    def pit(i):
        p = owner(i)
        k = i - (p - 1) * 7 + 1
        n = state["pits"][i]
        alt = f"Player {p} pit {k}: {n} stones"
        if playable(state, i):
            alt += f". Play it: {preview(state, i)[1]}"
            href = move_link(state, i)
        else:
            href = PROFILE if base else "#mangala"
        return (f'<td align="center"><a href="{href}"><img src="{cell_img(state, i, base)}" '
                f'width="64" alt="{alt}" title="{alt}"></a></td>')

    def store(p):
        n = state["pits"][STORE[p]]
        alt = f"Player {p} store: {n} stones"
        return (f'<td rowspan="2" align="center"><a href="{PROFILE}">'
                f'<img src="{cell_img(state, STORE[p], base)}" width="64" '
                f'alt="{alt}" title="{alt}"></a></td>')

    top = "".join(pit(i) for i in range(12, 6, -1))
    bottom = "".join(pit(i) for i in range(0, 6))
    return ('<table align="center">\n'
            f'<tr>{store(2)}{top}{store(1)}</tr>\n'
            f'<tr>{bottom}</tr>\n'
            '</table>')


def status_line(state):
    if state["winner"] is None:
        p = state["turn"]
        where = "top ⬆️" if p == 2 else "bottom ⬇️"
        return f"<b>▶ Player {p} to move</b> ({where} row): click a glowing pit"
    w = state["winner"]
    a, b = state["pits"][6], state["pits"][13]
    result = "🤝 It's a draw" if w == 0 else f"🏆 <b>Player {w} wins</b>"
    new = issue_link("mangala|new", "### 👇 Press **Submit new issue** to start a new game")
    return f'{result}, {a} to {b}. <a href="{new}"><b>Start a new game</b></a>'


def replay(state, base=""):
    """Animated replay of the last move, or '' if there is none."""
    last = state.get("last") or {}
    if not last.get("steps"):
        return ""
    who = f"@{last['user']} played Player {last['player']} pit {last['pit']}"
    pic = frame("replay", art().replay_svg(last["before"], last["steps"],
                                           last["after"], caption=who))
    return (f'<p align="center"><img src="{base}{pic}" width="560" '
            f'alt="Replay of the last move: {who}"></p>')


def render(state):
    rows = "\n".join(
        f"| {h['move']} | @{h['user']} | P{h['player']} | {h['pit']} | "
        f"{h['notes'] or '-'} |"
        for h in reversed(state["history"][-5:])
    ) or "| - | - | - | - | - |"
    last = state.get("last")
    last_title = (f"Last move: @{last['user']}" if last else "Last move")
    rp = replay(state)
    last_block = (f"<details>\n<summary>🎬 {last_title} (replay)</summary>\n\n{rp}\n\n</details>\n"
                  if rp else "")

    return f"""{START}
<a id="mangala"></a>
### Did you know a README can be alive? Try Mangala 👇

<p align="center">A real game of <a href="https://tr.wikipedia.org/wiki/Mangala">Mangala</a> shared by everyone who visits.</p>

{board_table(state)}

<p align="center">{status_line(state)}</p>

{last_block}
<details>
<summary>How to play</summary>

- **Click a glowing pit.** GitHub opens an issue showing your move; press **Submit**. A bot plays it, replies with the new board, and you can keep playing from there.
- **The chip on each glowing pit** says what that move earns: **+N** stones for your store, **↻** you go again, **·** nothing for your store, **🏁** ends the game.
- Stones are dropped one by one, counter-clockwise, starting in the pit you picked. A lone stone just moves to the next pit. Your opponent's store is skipped.
- **Last stone in your store**: go again. **Last stone makes an opponent's pit even**: capture it. **Last stone in an empty pit on your side**: capture it plus the pit opposite.
- When one side runs out, that player also takes every stone left on the other side. Most stones wins.

</details>

<details>
<summary>Recent moves</summary>

| # | Player | Side | Pit | Result |
|---|---|---|---|---|
{rows}

</details>
{END}"""


def comment(state, ok, message, sha):
    """Markdown for the bot's reply: what happened, the new board (clickable,
    pinned to the commit), and a way back."""
    base = f"{RAW}/{sha}/"
    head = f"✅ {message}" if ok else f"❌ {message}"
    parts = [head, ""]
    if ok:
        rp = replay(state, base)
        if rp:
            parts += [rp, ""]
    if state["winner"] is None:
        parts += ["**Keep playing**: click a glowing pit below.", "",
                  board_table(state, base), "",
                  f'<p align="center">{status_line(state)}</p>']
    else:
        parts += [f'<p align="center">{status_line(state)}</p>']
    parts += ["", f"[← Back to the board]({PROFILE})"]
    return "\n".join(parts)


def write_readme(state):
    _used.clear()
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
    prune_frames()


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
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    state["history"].append(entry)
    # Only the latest move keeps the full trace, for the board marks and replay.
    state["last"] = dict(entry, **{"from": trace.get("from"),
                                   "land": trace.get("land"),
                                   "before": trace.get("before"),
                                   "steps": trace.get("steps"),
                                   "after": list(state["pits"])})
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
    elif sys.argv[1:2] == ["comment"]:
        # game.py comment <true|false> <commit sha> <message>
        print(comment(load(), sys.argv[2] == "true", sys.argv[4], sys.argv[3]))
    elif sys.argv[1:2] == ["play"]:
        ok, msg = play(sys.argv[2], sys.argv[3])
        print(msg)
        sys.exit(0 if ok else 3)   # 3 = move rejected, nothing written
    else:
        sys.exit(__doc__)
