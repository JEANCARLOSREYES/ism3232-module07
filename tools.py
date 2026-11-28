import re

import database


class PortfolioIQTools:
    def __init__(self, db_file):
        """Store the database path.

        Args:
            db_file: Path to the PortfolioIQ database.
        """
        self.db_file = db_file

    def tool_list(self):
        """Return the tools the model can call.

        Args:
            None.
        """
        return [
            self.look_up_security,
            self.look_up_portfolio,
            self.request_allocation_change,
            self.check_request,
        ]

    def look_up_security(self, symbol: str):
        """Look up a security and its simulated price.

        Args:
            symbol: A security symbol like AAPL, or a sentence containing it.
        """
        for word in self.words(symbol).split():
            security = database.find_security(self.db_file, word.upper().lstrip("$"))
            if security is not None:
                return (
                    f"{security['symbol']} is {security['name']} "
                    f"({security['asset_type']}). {security['description']} "
                    f"The simulated price is ${security['simulated_price']:.2f}."
                )
        return "That security was not found. Please give a symbol like AAPL."

    def look_up_portfolio(self, portfolio_id: str):
        """Look up the stock and bond allocation of an example portfolio.

        Args:
            portfolio_id: An ID like P100, or a sentence containing it.
        """
        for word in self.words(portfolio_id).split():
            portfolio = database.find_portfolio(self.db_file, word.upper())
            if portfolio is not None:
                stocks = portfolio["stock_percent"]
                return (
                    f"{portfolio['portfolio_id']} is the {portfolio['name']}. "
                    f"Its simulated allocation is {stocks}% stocks "
                    f"and {100 - stocks}% bonds."
                )
        return "That example portfolio was not found. Please give an ID like P100."

    def request_allocation_change(self, portfolio_id: str, new_stock_percent: int):
        """File an allocation change for staff review.

        Args:
            portfolio_id: The example portfolio ID, like P100.
            new_stock_percent: A whole stock percentage from 0 to 100.
        """
        portfolio_id = portfolio_id.upper()
        if database.find_portfolio(self.db_file, portfolio_id) is None:
            return "That example portfolio was not found. Please give an ID like P100."

        percent = str(new_stock_percent)
        if not re.fullmatch(r"[0-9]{1,3}", percent) or int(percent) > 100:
            return "Give a whole stock percentage from 0 to 100."

        number = database.add_change_request(self.db_file, portfolio_id, int(percent))
        return (
            f"Request {number} was sent to staff. The allocation has not changed yet."
        )

    def check_request(self, number: str):
        """Check the status of a change request.

        Args:
            number: The request number, like 3.
        """
        try:
            request = database.find_request(self.db_file, int(number))
        except ValueError:
            return "Request numbers look like 3."
        except OverflowError:
            return f"There is no request {number}."

        if request is None:
            return f"There is no request {number}."

        portfolio_id = request["portfolio_id"]
        if request["status"] == "waiting":
            return (
                f"Request {number} for portfolio {portfolio_id} is waiting for staff."
            )
        return f"Request {number} for portfolio {portfolio_id} was {request['status']}."

    def run(self, name, arguments, history):
        """Validate the requested tool and its arguments before running it."""
        if name == "look_up_security":
            symbol = self.clean(arguments, "symbol")
            if not symbol:
                return "The security symbol is missing. Ask the customer for it."
            if not self.customer_said(history, symbol):
                return "The customer has not given that security symbol."
            return self.look_up_security(symbol)

        if name == "look_up_portfolio":
            portfolio_id = self.clean(arguments, "portfolio_id")
            if not portfolio_id:
                return "The portfolio ID is missing. Ask the customer for it."
            if not self.customer_said(history, portfolio_id):
                return "The customer has not given that portfolio ID."
            return self.look_up_portfolio(portfolio_id)

        if name == "request_allocation_change":
            portfolio_id = self.clean(arguments, "portfolio_id")
            percent = self.clean(arguments, "new_stock_percent")
            if not portfolio_id or not percent:
                return "The portfolio ID and new stock percentage are both needed."
            if not self.customer_said(history, portfolio_id):
                return "The customer has not given that portfolio ID."
            if not re.fullmatch(r"[0-9]{1,3}", percent) or int(percent) > 100:
                return "Give a whole stock percentage from 0 to 100."
            if not self.customer_gave_percent(history, int(percent)):
                return "The customer has not given that stock percentage."
            return self.request_allocation_change(portfolio_id, int(percent))

        if name == "check_request":
            number = self.clean(arguments, "number")
            if not number:
                return "The request number is missing. Ask the customer for it."
            if not self.customer_said(history, number):
                return "The customer has not given that request number."
            return self.check_request(number)

        return f"There is no tool named {name}."

    def customer_gave_percent(self, history, percent):
        """Check for the percentage in customer messages, with or without %."""
        for message in history:
            if message["role"] == "user":
                numbers = re.findall(
                    r"(?<![\w.+-])\d{1,3}%?(?![\w%]|\.\d)", message["content"]
                )
                if any(int(number.rstrip("%")) == percent for number in numbers):
                    return True
        return False

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
