from psyflow import StimUnit, next_trial_id, set_trial_context

from .utils import LETTER_KEYS, TONE_KEYS, TrialPlan, score


def _events(unit):
    return zip(unit.get_state("responses"), unit.get_state("response_times"))


def run_trial(win, kb, settings, condition, stim_bank, trigger_runtime, block_id=None, block_idx=None):
    if not isinstance(condition, TrialPlan):
        raise TypeError("PRP requires TrialPlan")
    plan = condition
    trial_id = next_trial_id()
    factors = plan.to_dict()
    data = dict(trial_id=trial_id, phase="dual_response", block_id=block_id, block_idx=block_idx,
                subject_id=settings.subject_id, run_mode=settings.run_mode,
                schedule_seed=int(settings.plan_seed) + block_idx, **factors)
    codes = settings.triggers
    tone_keys = list(TONE_KEYS.values())
    all_keys = tone_keys + list(LETTER_KEYS.values())
    tone = f"tone_{plan.tone}"
    letter = f"letter_{plan.letter.lower()}"
    window = float(settings.response_window)

    def stage(label, phase, duration, keys, stimulus_id, *stimuli):
        unit = StimUnit(label, win, kb, runtime=trigger_runtime).add_stim(*stimuli)
        set_trial_context(
            unit, trial_id=trial_id, phase=phase, deadline_s=duration, valid_keys=keys,
            block_id=block_id, condition_id=str(plan), task_factors={**factors, "stage": phase},
            stim_id=stimulus_id,
        )
        return unit

    # Build the letter before either onset, especially for the 50 ms SOA.
    cross = stim_bank.get("fixation")
    fixation = stage("fixation", "fixation", settings.fixation_duration, [], "fixation", cross)
    s1 = stage("s1_soa", "task1_response", plan.soa, tone_keys, tone, cross, stim_bank.get(tone))
    s2 = stage("dual_response", "dual_response", window, all_keys, letter,
               stim_bank.rebuild("letter", text=plan.letter))
    iti = stage("iti", "iti", settings.iti_duration, [], "fixation", cross)

    fixation.show(duration=settings.fixation_duration, onset_trigger=codes["fixation"]).to_dict(data)
    s1.capture_response(
        keys=tone_keys, duration=plan.soa, onset_trigger=codes[tone],
        response_trigger={k: codes[f"response_{k}"] for k in tone_keys},
        count_responses=True, terminate_on_response=False,
    )
    s2.capture_response(
        keys=all_keys, duration=window, onset_trigger=codes[letter],
        response_trigger={k: codes[f"response_{k}"] for k in all_keys},
        timeout_trigger=codes["timeout"], count_responses=True, terminate_on_response=False,
    )
    iti.show(duration=settings.iti_duration, onset_trigger=codes["iti"]).to_dict(data)
    s1.to_dict(data)
    s2.to_dict(data)
    gap = s2.get_state("flip_time") - s1.get_state("flip_time")
    data.update(score(plan, _events(s1), _events(s2), gap, window))
    return data
