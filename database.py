import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the last inserted row ID."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and sample rows unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_security(db_file, symbol):
    return query_one(db_file, "SELECT * FROM securities WHERE symbol = ?", (symbol,))


def find_portfolio(db_file, portfolio_id):
    return query_one(
        db_file, "SELECT * FROM portfolios WHERE portfolio_id = ?", (portfolio_id,)
    )


def add_change_request(db_file, portfolio_id, new_stock_percent):
    return change(
        db_file,
        "INSERT INTO change_requests (portfolio_id, new_value) VALUES (?, ?)",
        (portfolio_id, str(new_stock_percent)),
    )


def find_request(db_file, number):
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = ? ORDER BY number",
        ("waiting",),
    )


def all_portfolios(db_file):
    return query_all(db_file, "SELECT * FROM portfolios ORDER BY portfolio_id")


def approve_request(db_file, number):
    return review_request(db_file, number, "approved")


def reject_request(db_file, number):
    return review_request(db_file, number, "rejected")


def review_request(db_file, number, decision):
    if decision not in ("approved", "rejected"):
        return "Decision must be approved or rejected."

    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            request = conn.execute(
                "SELECT * FROM change_requests WHERE number = ?", (number,)
            ).fetchone()

            if request is None:
                return f"There is no request {number}."
            if request["status"] != "waiting":
                return f"Request {number} is already {request['status']}."

            if decision == "approved":
                result = conn.execute(
                    "UPDATE portfolios SET stock_percent = ? WHERE portfolio_id = ?",
                    (int(request["new_value"]), request["portfolio_id"]),
                )
                if result.rowcount != 1:
                    return f"Portfolio {request['portfolio_id']} was not found."

            conn.execute(
                "UPDATE change_requests SET status = ? WHERE number = ?",
                (decision, number),
            )
        return f"Request {number} {decision}."
    finally:
        conn.close()


def portfolios_by_stock_percent(db_file):
    """Return how many portfolios have each stock percentage."""
    sql = (
        "SELECT stock_percent, COUNT(*) AS portfolios "
        "FROM portfolios GROUP BY stock_percent ORDER BY stock_percent"
    )
    return query_all(db_file, sql)


def set_portfolio_stock_percent(db_file, portfolio_id, stock_percent):
    """Change the stock percentage for one portfolio."""
    change(
        db_file,
        "UPDATE portfolios SET stock_percent = ? WHERE portfolio_id = ?",
        (stock_percent, portfolio_id),
    )


def reset_database(db_file):
    """Delete all three tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS securities")
    conn.execute("DROP TABLE IF EXISTS portfolios")
    conn.commit()
    conn.close()
    create_tables(db_file)
