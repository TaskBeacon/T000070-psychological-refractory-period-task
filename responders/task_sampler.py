from psyflow.sim.contracts import Action
class TaskSamplerResponder:
 def __init__(self,accuracy=.95,rt1=.02,rt2=.03):self.accuracy=accuracy;self.rt1=rt1;self.rt2=rt2;self.rng=None
 def start_session(self,session,rng):self.rng=rng
 def on_feedback(self,fb):pass
 def end_session(self):pass
 def act(self,obs):
  keys=[str(k)for k in(obs.valid_keys or[])];f=dict(getattr(obs,"task_factors",{})or{});phase=str(f.get("stage",getattr(obs,"phase","")))
  if not keys:return Action(key=None,rt_s=None)
  if phase in{"instruction","practice_summary","good_bye"}:return Action(key="space",rt_s=.02)
  is_task1=phase in{"task1_response","late_task1_response"};correct=str(f.get("task1_correct_key" if is_task1 else"task2_correct_key",keys[0]));choose=(self.rng.random()if self.rng else 0)<=self.accuracy;return Action(key=correct if choose else next((k for k in keys if k!=correct),keys[0]),rt_s=self.rt1 if is_task1 else self.rt2)
