from __future__ import annotations
import json
from triage.dispatch import run_tool


def run_agent(question:str, llm, tools:dict, schemas:list[dict], max_steps=5, verbose=True) -> dict:
    messages = [{"role":"user",
                "content": question}] # user messages with the question (user starts)


    for step in range(1, max_steps+1): # here the llm answers to the agent
        response = llm(messages, schemas)
        
        messages.append({"role":"assistant", # the loop keeps appending to message for the llm to have the entire conversation so far for each call
                        "content": response.content})

        if response.stop_reason == "end_turn":
            answer = "".join(block.text for block in response.content 
                        if block.type == "text")
            if verbose:
                print(f"[step {step}] model: {answer!r}") # if we want the model to be chatty

            return {"status": "done", "answer": answer,
                    "steps": step, "messages": messages} # 


        elif response.stop_reason == "tool_use":
            results = []
            for block in response.content: # here the agent answers to llm
                if block.type == "tool_use":
                    # fn = tools[block.name]
                    # output = fn(**block.input) ###################################################################################
                    result = run_tool(block, tools)
                    results.append(result)
                    if verbose:
                        print(f"[step {step}] → {block.name}({block.input})")
                        print(f"[step {step}] ← {json.dumps(output)}")                        

                    results.append({"type": "tool_result",
                                    "tool_use_id": block.id, # the identity, match splips by it
                                    "content": json.dumps(output)})
            messages.append({"role":"user",
                             "content":results})
        
        else:
            if verbose:
                print(f"[step {step}] stopped: {response.stop_reason}")
                return {"status": "error", "answer": None, "steps": step,
                    "messages": messages, "stop_reason": response.stop_reason}

    return {"status": "max_steps", "answer": None,
            "steps": max_steps, "messages": messages}

