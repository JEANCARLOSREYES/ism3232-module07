# fallback_model.py
# Author: Jean Carlos Reyes-Munoz


class FallbackModel:
    """Ask the first model. If it has no answer, ask the second one."""

    def __init__(self, first, second):
        """Store the two models, in the otder they are asked."""
        self.first = first
        self.second = second

    def decide(self, instructions, history, tools):
        """Return the first model's decision, or the second's if the first has none."""
        decision = self._decide(self.first, instructions, history, tools)
        if decision is None:
            return self._decide(self.second, instructions, history, tools)
        return decision

    def _decide(self, model, instructions, history, tools):
        """Normalize either a tool-aware decision or a text-only model reply."""
        if hasattr(model, "decide"):
            return model.decide(instructions, history, tools)
        reply = model.reply(instructions, history)
        if reply is None:
            return None
        return {"text": reply}
