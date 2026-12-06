# app.py
# Author: Jean Carlos Reyes-Munoz

import streamlit as st

from agent import SupportChatbot
from database import (
    all_portfolios,
    approve_request,
    create_tables,
    portfolios_by_stock_percent,
    reject_request,
    set_portfolio_stock_percent,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import PortfolioIQTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model selected in the sidebar."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Display dollar signs as regular text."""
    st.markdown(text.replace("$", "\\$"))


create_tables(DB_FILE)
st.title("PortfolioIQ")
choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is unavailable, keyword rules answer lookups. "
    "Filing an allocation request through chat requires the course model."
)

if "bot" not in st.session_state:
    tools = PortfolioIQTools(DB_FILE)
    st.session_state.bot = SupportChatbot(
        "PortfolioIQ", INSTRUCTIONS, tools, KeywordModel()
    )

bot = st.session_state.bot
bot.model = make_model(choice)

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])

    user_message = st.chat_input(
        "Ask PortfolioIQ about a portfolio, stock price, or allocation change"
    )
    if user_message:
        with st.spinner("PortfolioIQ is thinking..."):
            bot.respond(user_message)
        st.rerun()

with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    st.subheader("Waiting for approval")
    waiting = waiting_requests(DB_FILE)
    if waiting == []:
        st.write("Nothing is waiting.")

    for request in waiting:
        number = request["number"]
        text_col, approve_col, reject_col = st.columns([4, 1, 1])
        text_col.text(
            f"Request {number}: Change {request['portfolio_id']} "
            f"to {request['new_value']}% stocks"
        )
        if approve_col.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()
        if reject_col.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    st.subheader("Simulated portfolios")
    portfolios = all_portfolios(DB_FILE)
    st.dataframe(portfolios)

    st.subheader("Portfolios by stock percentage")
    st.dataframe(portfolios_by_stock_percent(DB_FILE))

    st.subheader("Edit a portfolio allocation")
    portfolio_ids = []
    for portfolio in portfolios:
        portfolio_ids.append(portfolio["portfolio_id"])

    with st.form("edit_allocation"):
        portfolio_id = st.selectbox("Portfolio", portfolio_ids)
        stock_percent = st.number_input(
            "New stock percentage", min_value=0, max_value=100, step=1
        )
        if st.form_submit_button("Save"):
            set_portfolio_stock_percent(DB_FILE, portfolio_id, int(stock_percent))
            st.session_state.notice = (
                f"{portfolio_id} now has {int(stock_percent)}% stocks."
            )
            st.rerun()
