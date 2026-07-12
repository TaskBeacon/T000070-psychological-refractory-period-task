from __future__ import annotations
import hashlib,random
from typing import Any
SOAS=(0.05,0.15,0.30,0.60,1.00)
class TrialPlan(str):
 def __new__(cls,*,soa:float,tone:str,letter:str,is_practice:bool,index:int):
  label=f"soa_{int(soa*1000)}_{tone}_{letter.lower()}";o=str.__new__(cls,label);o.soa=soa;o.tone=tone;o.letter=letter;o.is_practice=is_practice;o.index=index;return o
 def to_dict(self):return{"condition":str(self),"condition_id":str(self),"soa":self.soa,"soa_ms":int(self.soa*1000),"tone":self.tone,"letter":self.letter,"task1_correct_key":"f" if self.tone=="low" else "j","task2_correct_key":"k" if self.letter=="X" else "l","is_practice":self.is_practice,"trial_index_in_block":self.index}
def plans(repetitions:int,seed:int,practice=False):
 rng=random.Random(int.from_bytes(hashlib.blake2b(f"{seed}|prp|{practice}".encode(),digest_size=8).digest(),"big"));x=[{"soa":s,"tone":t,"letter":l}for s in SOAS for t in("low","high")for l in("X","O")for _ in range(repetitions)];rng.shuffle(x);return[TrialPlan(**v,is_practice=practice,index=i)for i,v in enumerate(x)]
def summary(rows):
 scored=[r for r in rows if not bool(r.get("is_practice"))];out={"task1_accuracy":sum(bool(r.get("task1_correct"))for r in scored)/len(scored)if scored else 0,"task2_accuracy":sum(bool(r.get("task2_correct"))for r in scored)/len(scored)if scored else 0}
 for s in SOAS:
  g=[r for r in scored if float(r.get("soa",0))==s and bool(r.get("task2_correct")) and r.get("task2_rt")not in(None,"")];out[f"rt2_{int(s*1000)}"]=sum(float(r["task2_rt"])for r in g)/len(g)if g else 0
 out["prp_effect"]=out["rt2_50"]-out["rt2_1000"];return out
