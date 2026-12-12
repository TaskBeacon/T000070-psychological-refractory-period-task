from __future__ import annotations

from itertools import product
import random
from statistics import mean

SOAS = (.05, .15, .30, .60, 1.)
TONE_KEYS = {"low": "f", "high": "j"}
LETTER_KEYS = {"X": "k", "O": "l"}


class TrialPlan(str):
    def __new__(cls, *, soa, tone, letter, is_practice, index):
        obj = super().__new__(cls, f"soa_{int(soa * 1000)}_{tone}_{letter.lower()}")
        obj.soa, obj.tone, obj.letter = soa, tone, letter
        obj.is_practice, obj.index = is_practice, index
        return obj

    def to_dict(self):
        return {
            "condition": str(self), "condition_id": str(self),
            "soa": self.soa, "soa_ms": int(self.soa * 1000),
            "tone": self.tone, "letter": self.letter,
            "task1_correct_key": TONE_KEYS[self.tone],
            "task2_correct_key": LETTER_KEYS[self.letter],
            "is_practice": self.is_practice, "trial_index_in_block": self.index,
        }


def plans(repetitions: int, seed: int, practice=False):
    if repetitions < 1:
        raise ValueError("At least one repetition of each PRP cell is required")
    cells = list(product(SOAS, TONE_KEYS, LETTER_KEYS, range(repetitions)))
    random.Random(seed if practice else seed + 1).shuffle(cells)
    return [TrialPlan(soa=s, tone=t, letter=l, is_practice=practice, index=i)
            for i, (s, t, l, _) in enumerate(cells)]


def score(plan, early, joint, onset_gap, window):
    """Keep the first valid response per task, including R2 without R1."""
    tone = next(((k, rt) for k, rt in early if k in TONE_KEYS.values() and 0 <= rt < onset_gap), None)
    letter = None
    for key, rt in joint:
        if not 0 <= rt < window:
            continue
        if tone is None and key in TONE_KEYS.values():
            tone = (key, onset_gap + rt)
        if letter is None and key in LETTER_KEYS.values():
            letter = (key, rt)
    order = "incomplete"
    if tone and letter:
        order = "R1-R2" if tone[1] <= onset_gap + letter[1] else "R2-R1"
    return dict(
        onset_gap_s=onset_gap, response_window_s=window,
        task1_response=tone[0] if tone else "", task1_rt=tone[1] if tone else None,
        task1_correct=bool(tone and tone[0] == TONE_KEYS[plan.tone]), task1_timeout=tone is None,
        task2_response=letter[0] if letter else "", task2_rt=letter[1] if letter else None,
        task2_correct=bool(letter and letter[0] == LETTER_KEYS[plan.letter]), task2_timeout=letter is None,
        response_order=order, outcome="complete" if tone and letter else "timeout",
    )


def summary(rows):
    scored = [r for r in rows if r["is_practice"] is False]
    out = {f"task{n}_accuracy": mean(bool(r[f"task{n}_correct"]) for r in scored) if scored else 0
           for n in (1, 2)}
    for s in SOAS:
        values = [float(r["task2_rt"]) for r in scored if r["soa"] == s and r["task2_correct"]
                  and r.get("task2_rt") not in (None, "")]
        out[f"rt2_{int(s * 1000)}"] = mean(values) if values else None
    a, b = out["rt2_50"], out["rt2_1000"]
    out["prp_effect"] = None if a is None or b is None else a - b
    return out
