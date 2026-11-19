


"""
run_agent(question, llm, tools, schemas, max_steps=5, verbose=True):
    messages = [user message with the question]
    for step in 1..max_steps:
        response = llm(messages, schemas)
        append the assistant turn: role "assistant", content = response.content
        if response.stop_reason == "end_turn":
            answer = join the text of all blocks whose type is "text"
            return {"status": "done", "answer": answer, "steps": step, "messages": messages}
        # tool_use handling comes in step 2
    return {"status": "max_steps", "answer": None, "steps": max_steps, "messages": messages}
"""
def run_agent(question:dict, llm, tools:dict, schemas:dict, max_steps=5, verbose=True) -> dict:
    pass