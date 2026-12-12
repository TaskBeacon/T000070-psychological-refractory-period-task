from contextlib import nullcontext
from functools import partial
from pathlib import Path

import pandas as pd
from psychopy import core
from psyflow import (
    BlockUnit, StimBank, StimUnit, SubInfo, TaskSettings, context_from_config,
    initialize_exp, initialize_triggers, load_config, parse_task_run_options, runtime_context,
)

from src import plans, run_trial, summary

MODES = ("human", "qa", "sim")
DEFAULT_CONFIG_BY_MODE = {
    "human": "config/config.yaml",
    "qa": "config/config_qa.yaml",
    "sim": "config/config_scripted_sim.yaml",
}


def run(options):
    root = Path(__file__).resolve().parent
    cfg = load_config(str(options.config_path))
    if options.mode == "human" and ("qa" in cfg["raw"] or "sim" in cfg["raw"]):
        raise ValueError("Human runs cannot use diagnostic configs")
    ctx = None
    if options.mode in ("qa", "sim"):
        ctx = context_from_config(task_dir=root, config=cfg, mode=options.mode)

    with runtime_context(ctx) if ctx else nullcontext():
        if options.mode == "qa":
            subject = {"subject_id": "qa"}
        elif options.mode == "sim":
            subject = {"subject_id": str(ctx.session.participant_id or "sim")}
        else:
            subject = SubInfo(cfg["subform_config"]).collect()

        settings = TaskSettings.from_dict(cfg["task_config"])
        if ctx:
            settings.save_path = str(ctx.output_dir)
        settings.add_subinfo(subject)
        settings.run_mode = options.mode
        if options.mode == "qa":
            ctx.output_dir.mkdir(parents=True, exist_ok=True)
            settings.res_file = str(ctx.output_dir / "qa_trace.csv")
            settings.log_file = str(ctx.output_dir / "qa_psychopy.log")
            settings.json_file = str(ctx.output_dir / "qa_settings.json")

        settings.triggers = cfg["trigger_config"]
        trigger = initialize_triggers(mock=True) if ctx else initialize_triggers(cfg)
        win, kb = initialize_exp(settings)
        bank = StimBank(win, cfg["stim_config"]).preload_all()
        settings.save_to_json()
        trigger.send(settings.triggers["experiment_start"])
        rows = []
        for idx, (name, prompt) in enumerate([("practice", "instruction"), ("scored", "practice_summary")]):
            StimUnit(prompt, win, kb, runtime=trigger).add_stim(bank.get(prompt)).wait_and_continue()
            reps = int(getattr(settings, f"{name}_repetitions_per_cell"))
            seed = int(settings.plan_seed)
            labels = plans(reps, seed, idx == 0)
            block = BlockUnit(block_id=name, block_idx=idx, settings=settings, window=win,
                              keyboard=kb, seed=seed + idx)
            block.add_condition(labels)
            block.on_start(lambda _: trigger.send(settings.triggers["block_start"]))
            block.on_end(lambda _: trigger.send(settings.triggers["block_end"]))
            block.run_trial(partial(run_trial, stim_bank=bank, trigger_runtime=trigger,
                                    block_id=name, block_idx=idx)).to_dict(rows)

        pd.DataFrame(rows).to_csv(settings.res_file, index=False)
        result = summary(rows)
        effect = result["prp_effect"]
        goodbye = bank.get_and_format(
            "good_bye", a1=f"{result['task1_accuracy']:.1%}", a2=f"{result['task2_accuracy']:.1%}",
            effect="N/A" if effect is None else f"{effect * 1000:.0f}",
        )
        StimUnit("good_bye", win, kb, runtime=trigger).add_stim(goodbye).wait_and_continue(terminate=True)
        trigger.send(settings.triggers["experiment_end"])
        trigger.close()
        core.quit()


def main():
    run(parse_task_run_options(task_root=Path(__file__).resolve().parent,
                               description="Run PRP task", default_config_by_mode=DEFAULT_CONFIG_BY_MODE,
                               modes=MODES))


if __name__ == "__main__":
    main()
