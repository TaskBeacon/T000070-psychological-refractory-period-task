from psyflow.sim.contracts import Action


class TaskSamplerResponder:
    def __init__(self, accuracy=.95, rt1=.02, rt2=.03):
        self.accuracy, self.rt1, self.rt2 = accuracy, rt1, rt2
        self.rng = None

    def start_session(self, session, rng):
        self.rng = rng

    def on_feedback(self, fb):
        pass

    def end_session(self):
        pass

    def act(self, obs):
        keys = list(obs.valid_keys or [])
        if "space" in keys:
            return Action(key="space", rt_s=.02)
        factors = obs.task_factors or {}
        if not keys:
            return Action(key=None, rt_s=None)
        # The framework injects one action per window. Probe single omissions
        # on selected factorial cells, with no late replacement for a missed tone.
        tone = factors["stage"] == "task1_response"
        index = factors["trial_index_in_block"]
        if index == (3 if tone else 6):
            return Action(key=None, rt_s=None)
        alternatives = ["f", "j"] if tone else ["k", "l"]
        correct = factors["task1_correct_key" if tone else "task2_correct_key"]
        if self.rng is not None and self.rng.random() > self.accuracy:
            correct = next(k for k in alternatives if k != correct)
        return Action(key=correct, rt_s=self.rt1 if tone else self.rt2)
