from triage.llm import make_llm
from triage.agent import run_agent

r = run_agent("Say hello in five words.", llm=make_llm(), tools={}, schemas=[], max_steps=3, verbose=True)
print(r["status"], r["steps"])

r = run_agent("Write a long poem about proteins.", llm=make_llm(max_tokens=10),
              tools={}, schemas=[], max_steps=3, verbose=True)

print(r["status"], r.get("stop_reason"))