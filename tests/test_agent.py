import database
from agent import SupportChatbot
from fake_model import FakeModel
from tools import PortfolioIQTools


def make_bot(tmp_path, model):
    """Build a chatbot with a fresh test database."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot(
        "PortfolioIQ", "Be friendly.", PortfolioIQTools(db_file), model
    )


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants to call a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_security", {"symbol": "AAPL"}),
            {"text": "Apple's simulated price is $100.00."},
        ]
    )
    bot = make_bot(tmp_path, model)

    bot.respond("What is the simulated price for AAPL?")

    assert bot.history[1]["role"] == "tool"
    assert "Apple Inc." in bot.history[1]["content"]
    assert "simulated price is $100.00" in bot.history[1]["content"]


def test_made_up_percentage_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_allocation_change",
                {"portfolio_id": "P100", "new_stock_percent": 75},
            ),
            {"text": "What stock percentage would you like?"},
        ]
    )
    bot = make_bot(tmp_path, model)

    bot.respond("Please change the stock percentage for P100.")

    assert "has not given that stock percentage" in bot.history[1]["content"]
    assert database.waiting_requests(bot.tools.db_file) == []
