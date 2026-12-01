# Runs the repository's CognitiveFlowEngine (imf/cognitive_engine.py, d35ba31) as loaded by file path, without the model.
# Reproduces what scripts/benchmark_cognitive_flow_state_machine.py lines 169-172 do, for all clarity values 1..10 and phases.
# Also extracts verify_svg_xml (script lines 58-69) and feeds it malformed SVG.
import importlib.util,json,re,xml.etree.ElementTree as ET
spec=importlib.util.spec_from_file_location("ce","/downloads/imf/imf/cognitive_engine.py");ce=importlib.util.module_from_spec(spec);spec.loader.exec_module(ce)
E=ce.CognitiveFlowEngine
o={}
e=E("task");e.state.clarity_score=2;d=e.diagnose_bottleneck();f=e.apply_fix(d);o["benchmark_stress_test"]=dict(diag=d,fix=f,recovered_clarity=e.state.clarity_score)
rows={}
for c in range(1,11):
    e=E("task");e.state.clarity_score=c;d=e.diagnose_bottleneck();e.apply_fix(d);rows[c]=(d,e.state.clarity_score)
o["clarity_sweep_diag_and_clarity_after_fix"]=rows
src=open("/downloads/imf/scripts/benchmark_cognitive_flow_state_machine.py").read()
fn=re.search(r"def verify_svg_xml.*?\n\n",src,re.S).group(0)
ns={"ET":ET};exec(fn,ns);v=ns["verify_svg_xml"]
o["svg_checks"]={"well_formed":v("<svg viewBox='0 0 1 1'><path d='M0 0'/></svg>"),
 "unclosed_tag_with_viewBox_path":v("<svg viewBox='0 0 1 1'><path d='M0 0'></svg>"),
 "garbage_inside_with_viewBox_circle":v("<svg viewBox=x> <<<< circle ???? </svg>"),
 "no_viewBox_unclosed":v("<svg><path></svg>")}
print(json.dumps(o,indent=1));json.dump(o,open("exp75_cognitive_engine_diag.result.json","w"),indent=1)
