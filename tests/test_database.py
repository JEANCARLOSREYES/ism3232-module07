import database


def make_db(tmp_path):
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    securities_before = database.query_all(db_file, "SELECT * FROM securities")
    portfolios_before = database.all_portfolios(db_file)

    database.create_tables(db_file)

    assert len(database.query_all(db_file, "SELECT * FROM securities")) == len(
        securities_before
    )
    assert database.all_portfolios(db_file) == portfolios_before


def test_lookups_need_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)

    assert database.find_security(db_file, "AAPL")["name"] == "Apple Inc."
    assert database.find_security(db_file, "AAP") is None
    assert database.find_portfolio(db_file, "P100")["stock_percent"] == 60
    assert database.find_portfolio(db_file, "P10") is None


def test_sql_in_a_portfolio_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)

    assert database.find_portfolio(db_file, "P100' OR '1'='1") is None


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)

    first_number = database.add_change_request(db_file, "P100", 70)
    second_number = database.add_change_request(db_file, "P100", 80)

    assert first_number == 1
    assert second_number == 2
    assert database.find_request(db_file, first_number)["status"] == "waiting"
    assert [row["number"] for row in database.waiting_requests(db_file)] == [1, 2]
    assert database.find_portfolio(db_file, "P100")["stock_percent"] == 60


def test_approve_changes_the_allocation_once(tmp_path):
    db_file = make_db(tmp_path)
    number = database.add_change_request(db_file, "P100", 70)

    assert database.approve_request(db_file, number) == "Request 1 approved."
    assert database.find_portfolio(db_file, "P100")["stock_percent"] == 70
    assert database.find_request(db_file, number)["status"] == "approved"
    assert database.approve_request(db_file, number) == "Request 1 is already approved."
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    number = database.add_change_request(db_file, "P100", 70)

    assert database.reject_request(db_file, number) == "Request 1 rejected."
    assert database.find_request(db_file, number)["status"] == "rejected"
    assert database.approve_request(db_file, number) == "Request 1 is already rejected."
    assert database.find_portfolio(db_file, "P100")["stock_percent"] == 60
    assert database.waiting_requests(db_file) == []


def test_portfolios_by_stock_percent_counts_portfolios(tmp_path):
    db_file = make_db(tmp_path)
    database.set_portfolio_stock_percent(db_file, "P100", 40)

    assert database.portfolios_by_stock_percent(db_file) == [
        {"stock_percent": 20, "portfolios": 1},
        {"stock_percent": 40, "portfolios": 2},
        {"stock_percent": 80, "portfolios": 1},
        {"stock_percent": 100, "portfolios": 1},
    ]


def test_edit_changes_selected_portfolio(tmp_path):
    db_file = make_db(tmp_path)
    database.set_portfolio_stock_percent(db_file, "P100", 55)

    assert database.find_portfolio(db_file, "P100")["stock_percent"] == 55


def test_edit_leaves_other_portfolio_alone(tmp_path):
    db_file = make_db(tmp_path)
    database.set_portfolio_stock_percent(db_file, "P100", 55)

    assert database.find_portfolio(db_file, "P101")["stock_percent"] == 20
