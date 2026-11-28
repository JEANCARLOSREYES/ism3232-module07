# main.py
# Author: Jean Carlos Reyes-Munoz

from agent import SupportChatbot
from database import (
    all_portfolios,
    approve_request,
    create_tables,
    reject_request,
    waiting_requests,
)
from keyword_model import KeywordModel
from settings import DB_FILE, INSTRUCTIONS
from tools import PortfolioIQTools

create_tables(DB_FILE)
bot = SupportChatbot(
    "PortfolioIQ", INSTRUCTIONS, PortfolioIQTools(DB_FILE), KeywordModel()
)

print("Type a message, or type quit to stop.")
user_message = input("You: ")

while user_message.strip().lower() != "quit":
    print(f"{bot.name}: {bot.respond(user_message)}")
    user_message = input("You: ")

print(f"Messages in this conversation: {len(bot.history)}")

print("Staff review")
for request in waiting_requests(DB_FILE):
    number = request["number"]
    portfolio_id = request["portfolio_id"]
    new_stock_percent = request["new_value"]
    print(f"Request {number}: Change {portfolio_id} to {new_stock_percent}% stocks")

    answer = input("Approve? yes or no: ").strip().lower()
    if answer == "yes":
        print(approve_request(DB_FILE, number))
    elif answer == "no":
        print(reject_request(DB_FILE, number))
    else:
        print(f"Request {number} is still waiting.")

for portfolio in all_portfolios(DB_FILE):
    stocks = portfolio["stock_percent"]
    print(f"{portfolio['portfolio_id']}: {stocks}% stocks, {100 - stocks}% bonds")
