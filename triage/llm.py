import anthropic

MODEL = "claude-haiku-5-5"

def make_llm(model=MODEL, max_tokens=1024):
    client = anthropic.Anthropic()          # no key here: it finds your ant login

    def llm(messages, schemas):
        msg = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=messages,
            tools=schemas)
        
        return msg
    
    return llm