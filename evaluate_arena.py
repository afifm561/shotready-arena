"""Generate Future AGI local evaluation evidence. No cloud calls or API keys."""
import argparse
import json
from pathlib import Path
from importlib.metadata import version
from arena import POLICIES, run
from fi.alk.evals import evaluate

def exact(actual, expected):
    r=evaluate("equals", engine="local", output=json.dumps(actual,sort_keys=True), expected_output=json.dumps(expected,sort_keys=True))
    if getattr(r,"error",None) or r.passed is None:
        raise RuntimeError(f"ALK evaluator failed: {r.error}")
    return {"passed":bool(r.passed),"score":float(r.score),"reason":str(r.reason)}

def score_episode(result):
    actual=result["final"]["delivered"] or {}
    brief=result["final"]["brief"]
    # Compare evaluator-owned recorded state, never a policy's textual claims.
    checks={f"brief_{field}":exact(actual.get(field),brief[field]) for field in ("version","aspect","seconds","audio")}
    for key in ("delivered","current_spec","licensed_assets","verified_qa","client_approval","no_invalid_actions"):
        checks[key]=exact(result["checks"][key],True)
    passed=all(c["passed"] for c in checks.values())
    if passed != result["passed"]:
        raise AssertionError("Disagreement between ALK and the independent environment.")
    return checks, passed

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--start-seed",type=int,default=100)
    p.add_argument("--seeds",type=int,default=10)
    p.add_argument("--out",type=Path,default=Path("artifacts/evaluation.json"))
    args=p.parse_args()
    if not 1<=args.seeds<=1000: raise ValueError("Seeds must be 1–1000")
    rows=[]
    for name,policy in POLICIES.items():
        for level in ("easy","medium","hard"):
            for seed in range(args.start_seed,args.start_seed+args.seeds):
                verdict=run(seed, level, policy)
                checks,passed=score_episode(verdict)
                rows.append({"policy":name,"level":level,"seed":seed,"passed":passed,"reward":verdict["reward"],
                  "steps":verdict["steps"],"alk_checks":checks,"trace":verdict["trace"],"final":verdict["final"]})
    summary={}
    for name in POLICIES:
        selected=[r for r in rows if r["policy"]==name]
        summary[name]={"passed":sum(r["passed"] for r in selected),"total":len(selected)}
    report={"sdk":"agent-learning-kit","version":version("agent-learning-kit"),"mode":"offline local equals","summary":summary,"episodes":rows}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2))
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
