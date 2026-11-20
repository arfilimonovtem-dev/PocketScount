from __future__ import annotations

def run_agent(question:dict, llm, tools:dict, schemas:list[dict], max_steps=5, verbose=True) -> dict:
    messages = [{"role":"user",
                "content": question}] # user messages with the question (user starts)

    for step in range(1, max_steps+1):
        response = llm(messages, schemas)
        
        messages.append({"role":"assistant", # the loop keeps appending to message for the llm to have the entire conversation so far for each call
                        "content": response.content})
        """ It is a dict because the API needs both pieces: who said it (role) and what was said (content).
        {"role": "user",      "content": "What is the resolution of 1HSG?"}   # you wrote this
        {"role": "assistant", "content": [...]}                                 # the model wrote this
        
        """

        if response.stop_reason == "end_turn":
            answer = "".join(block.text for block in response.content 
                        if block.type == "text")
            if verbose:
                print(f"[step {step}] model: {answer!r}") # if we want the model to be chatty

            return {"status": "done", "answer": answer,
                    "steps": step, "messages": messages} # 
        """
        response
        ├── content       ← a list of "cards"
        │     └── card: type="text", text="1HSG is 2.0 Å."
        └── stop_reason   ← a sticky note on the envelope 
        """

    return {"status": "max_steps", "answer": None,
            "steps": max_steps, "messages": messages}

