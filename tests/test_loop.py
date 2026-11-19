from __future__ import annotations
from types import SimpleNamespace as NS

from triage.agent import run_agent

class FakeLLM:
    def __init__(self, replies:list):
        self.replies:list = replies
        self.calls:list = []

    def __call__(self, messages:list[dict], schema:list[dict]):
        self.calls.append((list(messages), list(schema))) # records a copy of messages in calls
        return self.replies.pop(0) # take one from the front INDEX ERROR, WILL RETURN TO IT LATER



def text_block(text):
    return NS(type="text", text=text)

def tool_block(id, name, input):
    return NS(type="tool_use", id=id, name=name, input=input)

def reply(*blocks, stop_reason):
    return NS(stop_reason=stop_reason, content=list(blocks))

"""
test_no_tool_call:
    fake = FakeLLM([ reply(text_block("1HSG is 2.0 Å."), stop_reason="end_turn") ])
    result = run_agent("What is the resolution of 1HSG?", llm=fake,
                       tools={}, schemas=[], max_steps=5, verbose=False)
    assert status is "done"
    assert answer is "1HSG is 2.0 Å."
    assert steps == 1
    assert the fake was called exactly once
    assert the first message the fake saw is the user question
"""

def test_no_tool_call():
    fake = FakeLLM()