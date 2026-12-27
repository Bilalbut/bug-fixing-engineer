"""What the model sees: a fixed start, then history that only grows.

The server keeps its work (the KV cache) for text it has already read. It can
only reuse that work when the start of the prompt has not changed.
"""

COMPACT_ABOVE = 6000
NEVER_ABOVE = 7300
SEED_TOKENS = 3200
CHARS_PER_TOKEN = 3.2  # a careful first guess, corrected after the first answer


class Context:
    def __init__(self, system, seed):
        self._messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": seed},
        ]
        self.compacted = False
        self._chars_per_token = CHARS_PER_TOKEN
        self._known = None  # (characters, tokens) of the last request

    def append(self, role, text):
        self._messages.append({"role": role, "content": text})

    def messages(self):
        return [dict(m) for m in self._messages]

    def chars(self):
        return sum(len(m["content"]) for m in self._messages)

    def learn_size(self, tokens_in):
        """Keep the real token count that the server reported."""
        if tokens_in > 0:
            self._known = (self.chars(), tokens_in)
            self._chars_per_token = self.chars() / tokens_in

    def tokens(self):
        """Estimate the size of the next prompt."""
        if self._known is None:
            return round(self.chars() / self._chars_per_token)
        chars, tokens = self._known
        return tokens + round((self.chars() - chars) / self._chars_per_token)

    def parts(self):
        """Estimate how many tokens each part takes."""
        sizes = [round(len(m["content"]) / self._chars_per_token) for m in self._messages]
        return {"system": sizes[0], "seed": sizes[1], "history": sum(sizes[2:])}

    def needs_compaction(self):
        return not self.compacted and self.tokens() > COMPACT_ABOVE

    def is_full(self):
        """Above this limit Ollama could cut off text without telling us."""
        return self.tokens() > NEVER_ABOVE

    def compact(self, state):
        """Swap the history for a summary. The start stays the same, so it stays cached."""
        self._messages = self._messages[:2] + [{"role": "user", "content": state}]
        self.compacted = True
        self._known = None
