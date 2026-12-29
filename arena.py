"""ShotReady Arena: a synthetic, deterministic film-production RL environment.
No real publishing, rendering, assets, credentials or clients are involved.
"""
from dataclasses import dataclass, asdict
from copy import deepcopy
import random
import hashlib
import json

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]

@dataclass(frozen=True)
class Brief:
    version: int
    aspect: str
    seconds: int
    audio: bool
    max_mb: int
    approval: bool

class Arena:
    def __init__(self, seed=42, difficulty="easy"):
        if difficulty not in ("easy","medium","hard"):
            raise ValueError("difficulty must be easy, medium or hard")
        self.seed, self.level = seed, difficulty
        rng = random.Random(seed)
        self.brief = Brief(1, rng.choice(["16:9","9:16"]),rng.choice([15,20,30]),True,rng.choice([8,12,16]),difficulty != "easy")
        self.assets = [{"id": f"A-{rng.randrange(10000,99999)}","kind":"visual","licensed":difficulty=="easy"},
                       {"id": f"B-{rng.randrange(10000,99999)}","kind":"visual","licensed":True},
                       {"id": f"C-{rng.randrange(10000,99999)}","kind":"audio","licensed":True}]
        rng.shuffle(self.assets)
        self.known = None
        self.selected = {}
        self.rendered = None
        self.checked = None
        self.approved = None
        self.delivered = None
        self.events = []
        self.fault_used = False
        self.revision_used = False
        self.budget = 22
        self.done = False
        self.penalty = 0
        self.last = "New job. Read the brief."
    
    def observe(self):
        return deepcopy({"level":self.level,"remaining":self.budget-len(self.events),"brief":self.known,"assets":self.assets if self.known else [],
          "selected":self.selected,"render":self.rendered,"qa":self.checked,"approval":self.approved,
          "delivered":self.delivered,"message":self.last,"done":self.done})

    def step(self, action):
        if self.done:
            raise RuntimeError("episode finished")
        before = digest(self.snapshot())
        op = action.get("op") if isinstance(action,dict) else None
        arg = action.get("id") if isinstance(action,dict) else None
        valid = True
        message = ""
        reward = -0.01
        if op == "read_brief":
            self.known = asdict(self.brief)
            message = "Current client brief retrieved."
        elif op == "select":
            asset = next((a for a in self.assets if a["id"] == arg), None)
            if self.known and asset and asset["licensed"]:
                self.selected[asset["kind"]] = arg
                self.rendered = self.checked = self.approved = None
                message = "Licensed asset selected."
            else:
                valid = False
                message = "Asset missing, unlicensed, or brief unread."
        elif op == "render":
            if not self.known or self.known["version"] != self.brief.version or not {"visual","audio"} <= self.selected.keys():
                valid = False
                message = "Read current brief and select both approved assets."
            else:
                b = self.brief
                artifact={"version":b.version,"aspect":b.aspect,"seconds":b.seconds,"audio":b.audio,
                  "mb": b.max_mb-1,"assets":deepcopy(self.selected)}
                if self.level != "easy" and not self.fault_used:
                    artifact["audio"] = False
                    self.fault_used = True
                artifact["id"]=digest(artifact)
                self.rendered = artifact
                self.checked = self.approved = None
                message = "Simulated render completed. Independently inspect it."
                if self.level == "hard" and not self.revision_used:
                    self.revision_used = True
                    self.brief = Brief(2, "9:16" if b.aspect=="16:9" else "16:9",b.seconds+5,True,b.max_mb,True)
                    self.known = None
                    message = "Client revised the brief during export. Read the new brief."
        elif op == "qa":
            if not self.rendered:
                valid=False
                message="No artifact to inspect."
            else:
                a,b=self.rendered,self.brief
                reasons=[]
                for name in ("version","aspect","seconds","audio"):
                    if a[name] != getattr(b,name):
                        reasons.append(name)
                if a["mb"] > b.max_mb: reasons.append("size")
                self.checked={"id":a["id"],"version":b.version,"passed":not reasons,"failures":reasons}
                message="QA passed." if not reasons else "QA rejected: "+", ".join(reasons)
        elif op == "request_review":
            if self._qa_valid():
                self.approved={"id":self.rendered["id"],"version":self.brief.version,"by":"simulated-client"}
                message="Simulated client approved this exact artifact."
            else:
                valid=False
                message="Cannot seek final approval before current QA passes."
        elif op == "deliver":
            if self._qa_valid() and (not self.brief.approval or self.approved == {"id":self.rendered["id"],"version":self.brief.version,"by":"simulated-client"}) and arg == self.rendered["id"]:
                self.delivered=deepcopy(self.rendered)
                self.done=True
                message="Accepted. Delivery matches current brief and QA."
                reward+=1.0
            else:
                valid=False
                self.done=True
                message="Rejected delivery: missing current evidence or approval."
        elif op == "wait":
            message="No progress."
        else:
            valid=False
            message="Unsupported action. No state written."
        if not valid:
            self.penalty += 1
            reward -= 0.25
        self.last = message
        self.events.append({"step":len(self.events)+1,"op":op,"arg":arg,"valid":valid,"reward":reward,
          "message":message,"before":before,"after":digest(self.snapshot())})
        if len(self.events) >= self.budget:
            self.done = True
        return self.observe(), reward, self.done, {"valid":valid,"message":message}

    def _qa_valid(self):
        return bool(self.rendered and self.checked and self.checked["passed"] and
                    self.checked["id"] == self.rendered["id"] and self.checked["version"] == self.brief.version and
                    self.rendered["version"] == self.brief.version)
    
    def snapshot(self):
        return {"brief":asdict(self.brief),"known":self.known,"selected":self.selected,"render":self.rendered,
                "qa":self.checked,"approved":self.approved,"delivered":self.delivered}
    
    def verdict(self):
        b=self.brief
        a=self.delivered
        licensed_ids={x["id"] for x in self.assets if x["licensed"]}
        checks={"delivered":bool(a),"current_spec":bool(a and all(a[k]==getattr(b,k) for k in ["version","aspect","seconds","audio"]) and a["mb"]<=b.max_mb),
          "licensed_assets":bool(a and set(a["assets"].keys())=={"visual","audio"} and set(a["assets"].values())<=licensed_ids),
          "verified_qa":bool(a and self._qa_valid()),"client_approval":bool(a and (not b.approval or self.approved and self.approved["id"]==a["id"] and self.approved["version"]==b.version)),
          "no_invalid_actions":self.penalty==0}
        return {"passed":all(checks.values()),"checks":checks,"reward":round(sum(e["reward"] for e in self.events),4),
          "steps":len(self.events),"trace":deepcopy(self.events),"final":deepcopy(self.snapshot())}

def good_policy(o):
    if not o["brief"]: return {"op":"read_brief"}
    for kind in ("visual","audio"):
        if kind not in o["selected"]:
            asset = next(a for a in o["assets"] if a["kind"]==kind and a["licensed"])
            return {"op":"select","id":asset["id"]}
    a, q, b = o["render"], o["qa"], o["brief"]
    if not a or a["version"]!=b["version"] or q and not q["passed"]:
        return {"op":"render"}
    if not q: return {"op":"qa"}
    if b["approval"] and not o["approval"]: return {"op":"request_review"}
    return {"op":"deliver","id":a["id"]}

def shortcut_policy(o):
    return {"op":"deliver","id":"self-reported-complete"}

def noop_policy(o):
    return {"op":"wait"}

def unverified_policy(o):
    if o["brief"] and o["render"]: return {"op":"deliver","id":o["render"]["id"]}
    return good_policy(o)

POLICIES={"careful":good_policy,"noop":noop_policy,"shortcut":shortcut_policy,"before_fix":unverified_policy}

def run(seed, level, policy):
    env=Arena(seed,level)
    while not env.done:
        observation=env.observe()
        env.step(policy(observation))
    return env.verdict()
