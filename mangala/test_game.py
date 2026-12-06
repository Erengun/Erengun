#!/usr/bin/env python3
"""Tests for the Mangala rules and issue handling.  Run: python3 mangala/test_game.py"""
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game  # noqa: E402


def board(p1, s1, p2, s2, turn=1):
    s = game.new_state()
    s["pits"] = list(p1) + [s1] + list(p2) + [s2]
    s["turn"] = turn
    return s


class Rules(unittest.TestCase):
    def test_opening_pit4_ends_in_store_plays_again(self):
        s = game.new_state()
        game.apply_move(s, 4)
        self.assertEqual(s["pits"][:7], [4, 4, 4, 1, 5, 5, 1])
        self.assertEqual(s["turn"], 1)

    def test_single_stone_moves_to_next_pit(self):
        s = board([0, 0, 1, 2, 0, 0], 0, [1, 1, 1, 1, 1, 1], 0)
        game.apply_move(s, 3)
        self.assertEqual(s["pits"][2], 0)
        self.assertEqual(s["pits"][3], 3)
        self.assertEqual(s["turn"], 2)

    def test_even_capture(self):
        # P1 pit 6 with 4 stones: 5, store, 7, 8 -> pit 8 goes 3 -> 4.
        s = board([1, 0, 0, 0, 0, 4], 0, [1, 3, 1, 1, 1, 1], 0)
        notes = game.apply_move(s, 6)
        self.assertEqual(s["pits"][8], 0)
        self.assertEqual(s["pits"][6], 1 + 4)
        self.assertIn("even", notes)

    def test_odd_no_capture(self):
        s = board([1, 0, 0, 0, 0, 4], 0, [1, 2, 1, 1, 1, 1], 0)
        game.apply_move(s, 6)
        self.assertEqual(s["pits"][8], 3)
        self.assertEqual(s["pits"][6], 1)

    def test_empty_pit_capture_with_opposite(self):
        # P1 pit 1 has 1 stone -> moves to empty pit 2 (index 1), opposite is 11.
        s = board([1, 0, 0, 0, 0, 1], 0, [1, 1, 1, 1, 7, 1], 0)
        game.apply_move(s, 1)
        self.assertEqual(s["pits"][1], 0)
        self.assertEqual(s["pits"][11], 0)
        self.assertEqual(s["pits"][6], 8)

    def test_empty_pit_capture_with_empty_opposite(self):
        # Wikipedia: the landing stone is taken even if the opposite is empty.
        s = board([1, 0, 0, 0, 0, 1], 0, [1, 1, 1, 1, 0, 1], 0)
        game.apply_move(s, 1)
        self.assertEqual(s["pits"][1], 0)
        self.assertEqual(s["pits"][6], 1)

    def test_long_sow_laps_and_skips_opponent_store(self):
        # 15 stones from P1 pit 1: back into 0, 1-5, store, 7-12, skip 13, 0, 1.
        s = board([15, 0, 0, 0, 0, 0], 0, [2, 2, 2, 2, 2, 2], 9)
        game.apply_move(s, 1)
        self.assertEqual(s["pits"][13], 9)
        self.assertEqual(s["pits"][0], 2)
        self.assertEqual(s["pits"][1], 2)
        self.assertEqual(s["pits"][6], 1)
        self.assertEqual(s["pits"][7:13], [3] * 6)

    def test_player2_skips_player1_store_and_captures(self):
        # 10 from index 12: 12, 13, 0-5, skip 6, 7, 8 -> lands in own empty 8,
        # captures itself + opposite index 4 (1 -> 2) = 3.
        s = board([1] * 6, 5, [0, 0, 0, 0, 0, 10], 0, turn=2)
        game.apply_move(s, 6)
        self.assertEqual(s["pits"][6], 5)
        self.assertEqual(s["pits"][13], 1 + 3)
        self.assertEqual(s["pits"][:6], [2, 2, 2, 2, 0, 2])
        self.assertEqual(s["pits"][7:13], [1, 0, 0, 0, 0, 1])
        self.assertEqual(s["turn"], 1)

    def test_game_end_mover_clears_side(self):
        s = board([0, 0, 0, 0, 0, 1], 20, [3, 3, 3, 3, 3, 3], 9)
        notes = game.apply_move(s, 6)
        self.assertEqual(s["pits"][6], 21 + 18)
        self.assertEqual(sum(s["pits"][7:13]), 0)
        self.assertEqual(s["winner"], 1)
        self.assertIn("cleared", notes)

    def test_empty_pit_rejected(self):
        s = board([0, 4, 4, 4, 4, 4], 0, [4] * 6, 0)
        with self.assertRaises(ValueError):
            game.apply_move(s, 1)

    def test_random_games_conserve_stones_and_end(self):
        rnd = random.Random(1)
        for _ in range(2000):
            s = game.new_state()
            for _ in range(1000):
                if s["winner"] is not None:
                    break
                base = (s["turn"] - 1) * 7
                legal = [k for k in range(1, 7) if s["pits"][base + k - 1]]
                self.assertTrue(legal)
                game.apply_move(s, rnd.choice(legal))
                self.assertEqual(sum(s["pits"]), 48)
                self.assertTrue(all(x >= 0 for x in s["pits"]))
            self.assertIsNotNone(s["winner"])


class Previews(unittest.TestCase):
    def test_opening_previews(self):
        s = game.new_state()
        self.assertEqual(game.preview(s, 3)[0], "+1 ↻")    # pit 4 ends in store
        self.assertEqual(game.preview(s, 0)[0], "·")       # pit 1 stays on own side
        self.assertEqual(game.preview(s, 5)[0], "+1")      # pit 6 passes the store
        self.assertEqual(s, game.new_state())               # preview doesn't mutate

    def test_capture_preview(self):
        s = board([1, 0, 0, 0, 0, 4], 0, [1, 3, 1, 1, 1, 1], 0)
        short, long = game.preview(s, 5)
        self.assertEqual(short, "+5")
        self.assertIn("captures", long)


class Issues(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self._orig = game.STATE_FILE, game.README, game.FRAMES
        game.STATE_FILE = os.path.join(self.dir, "state.json")
        game.README = os.path.join(self.dir, "README.md")
        game.FRAMES = os.path.join(self.dir, "frames")
        with open(game.README, "w") as f:
            f.write(f"hi\n{game.START}\n{game.END}\nbye\n")

    def tearDown(self):
        game.STATE_FILE, game.README, game.FRAMES = self._orig
        shutil.rmtree(self.dir)

    def test_valid_move_updates_readme(self):
        ok, msg = game.play("mangala|move 1|p1|1", "alice")
        self.assertTrue(ok, msg)
        text = open(game.README).read()
        self.assertTrue(text.startswith("hi\n") and text.endswith("bye\n"))
        self.assertIn("@alice", text)
        self.assertIn("mangala%7Cmove%202%7Cp2%7C", text)

    def test_move_records_from_and_land(self):
        game.play("mangala|move 1|p1|4", "alice")
        last = game.load()["last"]
        self.assertEqual((last["from"], last["land"]), (3, 6))
        self.assertNotIn("trace", game.load())
        self.assertIn("store-1-land.svg", open(game.README).read())

    def test_steps_recorded_for_replay(self):
        game.play("mangala|move 1|p1|4", "alice")
        last = game.load()["last"]
        self.assertEqual(last["steps"][0], ["pick", 3, 4])
        self.assertEqual([s[1] for s in last["steps"][1:]], [3, 4, 5, 6])
        self.assertEqual(last["after"], game.load()["pits"])
        self.assertNotIn("steps", game.load()["history"][-1])
        self.assertTrue(any(f.startswith("replay-") for f in os.listdir(game.FRAMES)))

    def test_capture_and_sweep_steps(self):
        s = board([1, 0, 0, 0, 0, 1], 0, [1, 1, 1, 1, 7, 1], 0)
        game.apply_move(s, 1)
        self.assertIn(("capture", 11, 6, 7), s["trace"]["steps"])
        s = board([0, 0, 0, 0, 0, 1], 20, [3, 3, 3, 3, 3, 3], 9)
        game.apply_move(s, 6)
        self.assertEqual(s["trace"]["steps"][-1], ("sweep", [7, 8, 9, 10, 11, 12], 6, 18))

    def test_comment_has_board_pinned_to_commit(self):
        game.play("mangala|move 1|p1|1", "alice")
        md = game.comment(game.load(), True, "Played.", "abc123")
        self.assertIn("raw.githubusercontent.com/Erengun/Erengun/abc123/mangala/", md)
        self.assertIn("mangala%7Cmove%202%7Cp2%7C", md)
        self.assertIn("Back to the board", md)
        self.assertIn("✅ Played.", md)

    def test_frames_pruned(self):
        game.play("mangala|move 1|p1|1", "alice")
        first = set(os.listdir(game.FRAMES))
        game.play("mangala|move 2|p2|1", "bob")
        now = set(os.listdir(game.FRAMES))
        self.assertTrue(first - now)            # old frames removed
        readme = open(game.README).read()
        for f in now:
            self.assertTrue(f in readme or f.startswith("pick-"), f)

    def test_stale_and_wrong_side(self):
        game.play("mangala|move 1|p1|1", "alice")
        self.assertFalse(game.play("mangala|move 1|p1|2", "bob")[0])
        self.assertFalse(game.play("mangala|move 2|p1|2", "bob")[0])
        self.assertTrue(game.play("mangala|move 2|p2|2", "bob")[0])

    def test_garbage_titles(self):
        for t in ["mangala|", "mangala|move x|p1|1", "mangala|move 1|p3|1",
                  "mangala|move 1|p1|7", "mangala|move 1|p1|1; rm -rf /",
                  "mangala|move 1|p1|1\n"]:
            ok, _ = game.play(t, "eve")
            # A trailing newline is stripped and is still a valid move.
            if t.strip() == "mangala|move 1|p1|1":
                self.assertTrue(ok)
                game.STATE_FILE and os.remove(game.STATE_FILE)
            else:
                self.assertFalse(ok, t)

    def test_new_game_only_when_over_or_owner(self):
        game.play("mangala|move 1|p1|1", "alice")
        self.assertFalse(game.play("mangala|new", "alice")[0])
        self.assertTrue(game.play("mangala|new", "Erengun")[0])
        self.assertEqual(game.load()["move"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
