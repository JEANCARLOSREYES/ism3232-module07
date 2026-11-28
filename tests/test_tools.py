import database
from tools import PortfolioIQTools


def make_tools(tmp_path):
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return PortfolioIQTools(db_file)


def customer(text):
    return [{"role": "user", "content": text}]


def test_security_lookup_finds_symbol_in_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    question = "What is the simulated price of aapl?"
    reply = tools.run("look_up_security", {"symbol": question}, customer(question))

    assert "Apple Inc." in reply
    assert "simulated price is $100.00" in reply


def test_portfolio_lookup_finds_id_in_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    question = "How is portfolio p100 divided?"
    reply = tools.run(
        "look_up_portfolio", {"portfolio_id": question}, customer(question)
    )

    assert "60% stocks and 40% bonds" in reply


def test_allocation_change_waits_for_staff(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Please change P100 to 70% stocks.")
    reply = tools.run(
        "request_allocation_change",
        {"portfolio_id": "P100", "new_stock_percent": 70},
        history,
    )

    assert "Request 1 was sent to staff" in reply
    assert database.find_request(tools.db_file, 1)["status"] == "waiting"
    assert database.find_portfolio(tools.db_file, "P100")["stock_percent"] == 60

    status = tools.run(
        "check_request", {"number": "1"}, customer("What happened to request #1?")
    )
    assert "waiting for staff" in status


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)

    assert (
        tools.run("unknown", {}, customer("Hello")) == "There is no tool named unknown."
    )


def test_missing_portfolio_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("look_up_portfolio", {}, customer("How is it divided?"))

    assert "portfolio ID is missing" in reply


def test_made_up_portfolio_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "look_up_portfolio", {"portfolio_id": "P101"}, customer("How is P100 divided?")
    )

    assert "has not given that portfolio ID" in reply
