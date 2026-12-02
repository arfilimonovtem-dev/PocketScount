import anthropic

client = anthropic.Anthropic()          # no key here: it finds your ant login
msg = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=50,
    messages=[{"role": "user", "content": "Say hello in five words."}],
)
print(msg.stop_reason)
for block in msg.content:
    if block.type == "text":
        print(block.text)