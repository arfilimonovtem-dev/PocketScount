from triage.llm import make_llm
from triage.agent import run_agent
from triage.tools import TOOLS, SCHEMAS

QUESTIONS = [
    "What is the resolution of 1HSG, and is it good enough for docking?",
    "What can you help me with?",
    "What is the resolution of 1D3Z?",
]

llm = make_llm()

for q in QUESTIONS:
    print("=" * 70)
    print(f"Question: {q}")
    result = run_agent(question=q,
                       llm=llm,
                       tools=TOOLS,
                       schemas=SCHEMAS,
                       max_steps=5,
                       verbose=True)

    print(f"-> status={result['status']} steps={result['steps']}")