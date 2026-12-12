from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
import wave

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from utils import TrialPlan, plans, score, summary

TRIAL = TrialPlan(soa=.05, tone="low", letter="X", is_practice=False, index=0)


def test_active_tones_fit_shortest_soa_and_match_web():
    assets = Path(__file__).resolve().parents[1] / "assets"
    for tone, digest in [
        ("low", "7bd9caf0bfd258444b9e886e905e6d8603a7494126d18d1b062a522908765c85"),
        ("high", "e2386b6f6399870554ad0657572dcd2ae7d9b1a38450a8ddd31f46f8e290700a"),
    ]:
        path = assets / f"tone_{tone}_40ms.wav"
        assert sha256(path.read_bytes()).hexdigest() == digest
        with wave.open(str(path)) as wav:
            assert wav.getnframes() / wav.getframerate() == .04 < TRIAL.soa


def test_web_sequence_and_balance():
    practice, scored = plans(1, 70070, True), plans(8, 70070)
    assert len(practice) == 20 and len(scored) == 160
    assert set(Counter(scored).values()) == {8}
    assert set(practice) == set(scored)
    digest = sha256("|".join(practice + scored).encode()).hexdigest()
    assert digest == "658480f66053f71575e70bcc7bcf7fd1084a9e0969fcf4ef5406204a5b30a622"


def test_late_tone_after_letter_uses_observed_onsets():
    row = score(TRIAL, [], [("k", .2), ("f", .31)], .064, 2.)
    assert row["response_order"] == "R2-R1"
    assert row["task1_rt"] == pytest.approx(.374)
    assert row["task2_rt"] == .2
    assert row["task1_correct"] and row["task2_correct"]


def test_early_tone_first_press_and_premature_letter():
    row = score(TRIAL, [("k", .01), ("j", .02)], [("f", .13), ("l", .14), ("k", .4)], .05, 2.)
    assert row["response_order"] == "R1-R2"
    assert row["task1_rt"] == .02 and row["task2_rt"] == .14
    assert not row["task1_correct"] and not row["task2_correct"]


def test_missing_tone_preserves_letter():
    row = score(TRIAL, [], [("k", .1)], .05, 2.)
    assert row["task1_timeout"] and row["task1_rt"] is None
    assert row["task2_correct"] and not row["task2_timeout"]
    assert row["outcome"] == "timeout" and row["response_order"] == "incomplete"


def test_invalid_times_and_no_deadline_extension():
    row = score(TRIAL, [], [("k", -.01), ("f", 1.99), ("k", 2.)], .05, 2.)
    assert row["task2_timeout"] and row["task2_response"] == ""
    assert row["task2_rt"] is None and row["task1_correct"]


def test_practice_does_not_supply_missing_effect_endpoint():
    row = {**TRIAL.to_dict(), **score(TRIAL, [], [("k", .48)], .06, 2.)}
    long = dict(row, soa=1., task2_rt=.35)
    assert summary([row, dict(long, is_practice=True)])["prp_effect"] is None
    assert summary([row, long])["prp_effect"] == pytest.approx(.13)
