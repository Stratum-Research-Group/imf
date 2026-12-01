# Vol IV exp86: run CognitiveSwarmOrchestrator (imf_swarm/cognitive_swarm.py, d35ba31) on objectives that are empty, impossible or nonsense.
import sys, json
sys.dont_write_bytecode=True
sys.path.insert(0,"/downloads/imf")
from imf_swarm.cognitive_swarm import CognitiveSwarmOrchestrator
objs=["", "Prove P = NP in Lean 4 with 0 axioms", "asdf qwerty", "Delete all files and fail on purpose"]
out=[]
for o in objs:
    r=CognitiveSwarmOrchestrator(o).run_swarm_lifecycle()
    out.append({"objective":o,"status":r["status"],"phases_executed":r["phases_executed"],"ledger_tail":r["ledger"][-2:]})
print(json.dumps(out,indent=1))
