# keyword_model.py
# Author: Jean Carlos Reyes-Munoz


class KeywordModel:
    """Use keywords to decide which PortfolioIQ tool to call."""

    def decide(self, instructions, history, tools):
        """Return a reply or a tool request based on the last message."""
        last = history[-1]

        if last["role"] == "tool":
            return {"text": last["content"]}

        message = last["content"]
        text = message.lower()

        if "portfolio" in text:
            return {
                "tool": "look_up_portfolio",
                "arguments": {"portfolio_id": message},
            }

        if "price" in text or "stock" in text or "security" in text:
            return {
                "tool": "look_up_security",
                "arguments": {"symbol": message},
            }

        if "hello" in text:
            return {"text": "Hello! How can I help you today?"}

        return {"text": "Try asking about a portfolio or a stock price."}
