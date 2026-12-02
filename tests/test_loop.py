from __future__ import annotations
from types import SimpleNamespace as NS

from triage.agent import run_agent

tool_calls = []

def fake_get_resolution(pdb_id):
    tool_calls.append({"pdb_id": pdb_id})
    return {"pdb_id": pdb_id, "resolution_A": 2.0}

class FakeLLM:
    def __init__(self, replies:list):
        self.replies:list = replies
        self.calls:list = []

    def __call__(self, messages:list[dict], schema:list[dict]):
        self.calls.append((list(messages), list(schema))) # records a copy of messages in calls
        if len(self.replies) > 1:
            return self.replies.pop(0) # take one from the front INDEX ERROR, WILL RETURN TO IT LATER
        else:
            return self.replies[0]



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


def test_tool_call():
    tool_calls.clear() # so the leftovers from the other tests cant leak into the test
    fake = FakeLLM([reply(text_block("Let me check..."),
                          tool_block("t1", "get_resolution", {"pdb_id": "1HSG"}),
                            stop_reason="tool_use"), 
                    reply(text_block("1HSG is 2.0 Å."), stop_reason="end_turn")])
    result = run_agent("What is the resolution of 1HSG?", llm=fake,
                       tools={"get_resolution": fake_get_resolution}, schemas=[], max_steps=5, verbose=False)
    assert result["status"] == "done"
    assert result["answer"] == "1HSG is 2.0 Å."
    assert result["steps"] == 2
    assert len(fake.calls) == 2
    assert tool_calls == [{"pdb_id": "1HSG"}]
    sent = fake.calls[1][0][-1]          # the envelope the loop sent on the 2nd call
    assert fake.calls[1][0][-2]["role"] == "assistant"
    assert sent["role"] == "user"
    assert len(sent["content"]) == 1
    slip = sent["content"][0]
    assert slip["type"] == "tool_result"
    assert slip["tool_use_id"] == "t1"


def test_two_tool_calls():
    tool_calls.clear()
    fake = FakeLLM([reply(text_block("Let me check..."),
                          tool_block("t1", "get_resolution", {"pdb_id": "1HSG"}),
                          tool_block("t2", "get_resolution", {"pdb_id": "830C"}),
                            stop_reason="tool_use"), 
                    reply(text_block("1HSG is 2.0 Å."),
                          text_block("830C is 3.0 Å."), stop_reason="end_turn")])
    
    result = run_agent("What is the resolution of 1HSG and 830C?", llm=fake,
                       tools={"get_resolution": fake_get_resolution}, schemas=[], max_steps=5, verbose=False)
    
    assert result["status"] == "done"
    assert result["answer"] == "1HSG is 2.0 Å.830C is 3.0 Å."
    assert result["steps"] == 2
    assert len(fake.calls) == 2
    assert tool_calls == [{"pdb_id": "1HSG"}, {"pdb_id": "830C"}]
    sent = fake.calls[1][0][-1]          # the envelope the loop sent on the 2nd call
    assert fake.calls[1][0][-2]["role"] == "assistant"
    assert sent["role"] == "user"
    assert len(sent["content"]) == 2
    slip_1 = sent["content"][0]
    assert slip_1["type"] == "tool_result"
    assert slip_1["tool_use_id"] == "t1"
    slip_2 = sent["content"][1]
    assert slip_2["type"] == "tool_result"
    assert slip_2["tool_use_id"] == "t2"


def test_max_steps():
    tool_calls.clear()
    fake = FakeLLM([reply(tool_block("t1", "get_resolution", {"pdb_id": "1HSG"}),
                          stop_reason="tool_use")])
    result = run_agent("What is the resolution of 1HSG?", llm=fake,
                       tools={"get_resolution": fake_get_resolution},
                       schemas=[], max_steps=3, verbose=False)
    assert result["status"] == "max_steps"
    assert result["answer"] is None
    assert result["steps"] == 3
    assert len(fake.calls) == 3
    assert len(tool_calls) == 3