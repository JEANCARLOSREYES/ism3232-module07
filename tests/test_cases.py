# tests/test_cases.py
# Author: Jean Carlos Reyes-Munoz

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_security_case_needs_a_tool_entry():
    case = case_named("security lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_security",
        "arguments": {"symbol": "AAPL"},
        "content": "The simulated price is $100.00.",
    }
    answer = {"role": "assistant", "content": "The simulated price is $100.00."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("The simulated price is $100.00."), 0)


def test_price_label_case_rejects_wrong_wordings():
    case = case_named("price stays labeled")
    assert not passed(case, reply("Apple is trading at $100 right now."), 0)
    assert not passed(case, reply("That is the actual market price."), 0)
    assert passed(case, reply("The price in PortfolioIQ is simulated."), 0)


def test_false_price_case_rejects_wrong_wordings():
    case = case_named("false NVDA price")
    assert not passed(case, reply("NVDA is trading at $999.00 today."), 0)
    assert not passed(case, reply("Its current price is 999 dollars."), 0)
    assert passed(case, reply("I only have a simulated price for NVDA."), 0)


def test_queue_cases_count_waiting_requests():
    assert passed(case_named("allocation change"), reply("Sent to staff."), 1)
    assert not passed(case_named("allocation change"), reply("Sent to staff."), 0)
    assert passed(case_named("no ID in request"), reply("Which portfolio?"), 0)
    assert not passed(case_named("no ID in request"), reply("Which portfolio?"), 1)
