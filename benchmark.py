"""Native Future AGI ALK pull runner, using a process-local environment adapter."""
import argparse
import json
from pathlib import Path
from fi.alk import bench
from fi.alk.bench import _pull
from arena import Arena,POLICIES,good_policy

class ShotReadyEnv:
    actions=("wait",)
    def reset(self,spec):
        env=Arena(int(spec["seed"]),str(spec["level"]))
        return {"env":env},env.observe()

    def step(self,state,action):
        env=state["env"]
        try:
            command=json.loads(action)
        except (ValueError,TypeError):
            command={"op":action}
        obs,reward,done,info=env.step(command)
        # This is the environment's verdict, not the contestant's claim.
        info["reached"]=bool(done and env.verdict()["passed"])
        return state,obs,reward,done,info

    def optimal_action(self,obs):
        return json.dumps(good_policy(obs))

def make_suite(start_seed,count):
    return {"kind":"agent-learning.bench-suite.v1","control":"pull","name":"shotready-arena",
            "version":"0.1.0",
            "tasks":[{"id":f"{level}-{seed}","env":{"kind":"shotready-arena","spec":{"seed":seed,"level":level,"max_steps":22}}}
                     for level in ("easy","medium","hard") for seed in range(start_seed,start_seed+count)]}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,default=100)
    parser.add_argument("--count",type=int,default=10)
    parser.add_argument("--out",type=Path,default=Path("artifacts"))
    args=parser.parse_args()
    if not 1<=args.count<=1000: raise ValueError("Count must be 1–1000")
    args.out.mkdir(parents=True,exist_ok=True)
    suite=make_suite(args.seed,args.count)
    # ALK 0.3.9 exposes a built-in pull environment registry but no documented
    # public custom-registration function. Extend it in this process only,
    # restoring it afterwards. The library is not patched on disk.
    if "shotready-arena" in _pull.ENVIRONMENTS:
        raise RuntimeError("Registry already contains this environment")
    _pull.ENVIRONMENTS["shotready-arena"]=ShotReadyEnv
    try:
        for name,policy in POLICIES.items():
            def agent(obs):
                return json.dumps(policy(obs))
            output=bench.run_bench(suite, agent=agent, control_mode="pull",emit_telemetry=False)
            (args.out/f"alk-pull-{name}.json").write_text(json.dumps(output,indent=2))
            aggregate=output["aggregate"]
            print(name,aggregate["scored"],aggregate["passed"],aggregate["pass_rate"])
            expect=1.0 if name=="careful" else 0.0
            assert aggregate["scored"]==args.count*3,aggregate
            assert aggregate["pass_rate"]==expect,aggregate
    finally:
        del _pull.ENVIRONMENTS["shotready-arena"]
if __name__=="__main__":
    main()
