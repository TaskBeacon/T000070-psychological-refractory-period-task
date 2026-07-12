from __future__ import annotations

from psyflow import StimUnit, next_trial_id, set_trial_context

from .utils import TrialPlan


def _ctx(unit, trial_id, block_id, plan, phase, deadline, keys, stim_id):
    set_trial_context(
        unit, trial_id=trial_id, phase=phase, deadline_s=deadline, valid_keys=keys,
        block_id=block_id, condition_id=str(plan),
        task_factors={**plan.to_dict(), "stage": phase}, stim_id=stim_id,
    )


def run_trial(win, kb, settings, condition, stim_bank, trigger_runtime, block_id=None, block_idx=None):
    if not isinstance(condition, TrialPlan):
        raise TypeError("PRP requires TrialPlan")
    plan = condition
    factors = plan.to_dict()
    trial_id = next_trial_id()
    block_name = str(block_id or "scored")
    data = {"trial_id": trial_id, "phase": "dual_response", "block_id": block_name,
            "block_idx": int(block_idx or 0), **factors}

    fixation = StimUnit("fixation", win, kb, runtime=trigger_runtime).add_stim(stim_bank.get("fixation"))
    _ctx(fixation, trial_id, block_name, plan, "fixation", float(settings.fixation_duration), [], "fixation")
    fixation.show(duration=float(settings.fixation_duration), onset_trigger=settings.triggers.get("fixation")).to_dict(data)

    s1 = StimUnit("s1_soa", win, kb, runtime=trigger_runtime).add_stim(
        stim_bank.get("fixation"), stim_bank.get(f"tone_{plan.tone}"))
    _ctx(s1, trial_id, block_name, plan, "task1_response", plan.soa, ["f", "j"], f"tone_{plan.tone}")
    s1.capture_response(
        keys=["f", "j"], duration=plan.soa,
        onset_trigger=settings.triggers.get(f"tone_{plan.tone}"),
        response_trigger={"f": settings.triggers.get("response_f"), "j": settings.triggers.get("response_j")},
        terminate_on_response=False,
    ).to_dict(data)

    task1_key = s1.get_state("response", None)
    task1_rt = s1.get_state("rt", None)
    letter_stim = lambda: stim_bank.rebuild("letter", text=plan.letter)
    window = float(settings.response_window)

    if task1_key is None:
        late_r1 = StimUnit("late_task1_response", win, kb, runtime=trigger_runtime).add_stim(letter_stim())
        _ctx(late_r1, trial_id, block_name, plan, "late_task1_response", window, ["f", "j"], f"letter_{plan.letter.lower()}")
        late_r1.capture_response(
            keys=["f", "j"], duration=window,
            onset_trigger=settings.triggers.get(f"letter_{plan.letter.lower()}"),
            response_trigger={"f": settings.triggers.get("response_f"), "j": settings.triggers.get("response_j")},
            timeout_trigger=settings.triggers.get("timeout"), terminate_on_response=True,
        ).to_dict(data)
        task1_key = late_r1.get_state("response", None)
        late_rt = late_r1.get_state("rt", None)
        task1_rt = plan.soa + float(late_rt) if late_rt is not None else None
        elapsed_after_s2 = float(late_rt) if late_rt is not None else window
        task2_window = max(0.01, window - elapsed_after_s2)
        s2_onset_trigger = None
    else:
        elapsed_after_s2 = 0.0
        task2_window = window
        s2_onset_trigger = settings.triggers.get(f"letter_{plan.letter.lower()}")

    task2 = StimUnit("task2_response", win, kb, runtime=trigger_runtime).add_stim(letter_stim())
    _ctx(task2, trial_id, block_name, plan, "task2_response", task2_window, ["k", "l"], f"letter_{plan.letter.lower()}")
    task2.capture_response(
        keys=["k", "l"], duration=task2_window, onset_trigger=s2_onset_trigger,
        response_trigger={"k": settings.triggers.get("response_k"), "l": settings.triggers.get("response_l")},
        timeout_trigger=settings.triggers.get("timeout"), terminate_on_response=True,
    ).to_dict(data)
    task2_key = task2.get_state("response", None)
    task2_local_rt = task2.get_state("rt", None)
    task2_rt = elapsed_after_s2 + float(task2_local_rt) if task2_local_rt is not None else None

    data.update(
        task1_response=str(task1_key or ""), task1_rt=task1_rt,
        task1_correct=task1_key == factors["task1_correct_key"],
        task2_response=str(task2_key or ""), task2_rt=task2_rt,
        task2_correct=task2_key == factors["task2_correct_key"],
        response_order="R1-R2" if task1_key and task2_key else "incomplete",
        outcome="complete" if task1_key and task2_key else "timeout",
    )

    iti = StimUnit("iti", win, kb, runtime=trigger_runtime).add_stim(stim_bank.get("fixation"))
    set_trial_context(
        iti, trial_id=trial_id, phase="iti", deadline_s=float(settings.iti_duration), valid_keys=[],
        block_id=block_name, condition_id=str(plan),
        task_factors={**plan.to_dict(), "stage": "iti"}, stim_id="fixation",
    )
    iti.show(duration=float(settings.iti_duration), onset_trigger=settings.triggers.get("iti")).to_dict(data)
    return data
