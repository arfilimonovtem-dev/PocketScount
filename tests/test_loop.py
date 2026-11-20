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


def test_no_tool_call(): # test if the model response rightaway without the need for tool call
    fake = FakeLLM([reply(text_block("1HSG is 2.0 Å."), stop_reason="end_turn") ])
    result = run_agent("What is the resolution of 1HSG?", llm=fake,
                       tools={}, schemas=[], max_steps=5, verbose=False)
    assert result["status"] == "done" # no problems
    assert result["answer"] == "1HSG is 2.0 Å." # model's response
    assert result["steps"] == 1 # one call, one step
    assert len(fake.calls) == 1 # assert that llm was called exactly ones
    assert fake.calls[0][0][0] == {"role": "user",                 # fake calls
                                   "content": "What is the resolution of 1HSG?"}
