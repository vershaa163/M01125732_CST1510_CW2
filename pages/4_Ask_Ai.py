
import os
import streamlit as st
from pathlib import Path

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.db import connect_database
from app_model.records import get_all_records
from app_model.session import require_login

st.set_page_config(
    page_title="CoviScope | AI Assistant",
    page_icon="🤖",
    layout="wide"
)

require_login()

# Load AI Assistant CSS
css_path = Path(__file__).resolve().parent.parent / "assets" / "ai.css"

with open(css_path, encoding="utf-8") as file:
    st.markdown(
        f"<style>{file.read()}</style>",
        unsafe_allow_html=True
    )


def find_api_key():
    """Look for the API key in the environment or Streamlit secrets."""

    key = os.environ.get("AI_API_KEY")

    if key:
        return key

    try:
        return st.secrets["AI_API_KEY"]

    except Exception:
        return None


# ==============================
# PAGE HEADING
# ==============================

st.markdown(
    """
    <div class="ai-title">
        🤖 CoviScope AI
    </div>
    <div class="ai-subtitle">
        Your intelligent COVID-19 data assistant.
    </div>
    """,
    unsafe_allow_html=True
)

# Check API key
api_key = find_api_key()

if not api_key:
    st.info(
        "An API key is required to use the AI Assistant.\n\n"
        "1. Obtain an API key from your AI provider.\n"
        "2. Copy `.streamlit/secrets.toml.example` "
        "to `.streamlit/secrets.toml`.\n"
        "3. Add your API key and restart the application."
    )
    st.stop()

# Retrieve dataset
conn = connect_database()

try:
    df = get_all_records(conn)

except Exception:
    st.error("Unable to retrieve the dataset.")
    st.stop()

finally:
    conn.close()

if df.empty:
    st.info(
        "The database is empty. "
        "Run python load_data.py first."
    )
    st.stop()

# Initialise conversation history
if "chat" not in st.session_state:
    st.session_state["chat"] = []

# ==============================
# SUMMARY CARDS
# ==============================

c1, c2 = st.columns(2)

c1.metric(
    "Dataset Records",
    f"{len(df):,}"
)

c2.metric(
    "AI Provider",
    AI_PROVIDER.title()
)

# Store selected question
suggested_question = None

# ==============================
# WELCOME AND SUGGESTIONS
# ==============================

if not st.session_state["chat"]:

    st.markdown(
        """
        <div class="ai-welcome">
            <div class="ai-welcome-title">
                How can I help you today?
            </div>
            <div class="ai-welcome-description">
                Explore your COVID-19 dataset through
                natural language. Compare countries,
                discover statistics, analyse relationships
                and gain meaningful insights directly
                from your stored data.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.subheader("Suggested questions")

    left, right = st.columns(2)

    with left:

        if st.button(
            "🌍 Which continent has the highest total cases?",
            use_container_width=True,
            key="suggestion_1"
        ):
            suggested_question = (
                "Which continent has the highest total cases?"
            )

        if st.button(
            "📊 Which five countries have the highest cases?",
            use_container_width=True,
            key="suggestion_2"
        ):
            suggested_question = (
                "Which five countries have the highest cases?"
            )

    with right:

        if st.button(
            "🔍 Compare Mauritius and Seychelles.",
            use_container_width=True,
            key="suggestion_3"
        ):
            suggested_question = (
                "Compare Mauritius and Seychelles."
            )

        if st.button(
            "📈 What percentage of global cases comes from Africa?",
            use_container_width=True,
            key="suggestion_4"
        ):
            suggested_question = (
                "What percentage of global cases comes from Africa?"
            )
# ==============================
# CONVERSATION CONTROLS
# ==============================

if st.session_state["chat"]:

    left, right = st.columns([3, 1])

    with left:
        st.subheader("Your conversation")

    with right:
        if st.button(
            "🗑️ Clear conversation",
            use_container_width=True,
            key="clear_chat"
        ):
            st.session_state["chat"] = []
            st.rerun()

st.divider()

# ==============================
# DISPLAY CHAT HISTORY
# ==============================

for message in st.session_state["chat"]:

    with st.chat_message(message["role"]):
        st.write(message["content"])

# ==============================
# CHAT INPUT
# ==============================

typed_question = st.chat_input(
    "Ask anything about your dataset..."
)

question = suggested_question or typed_question

# ==============================
# GENERATE AI RESPONSE
# ==============================

if question and question.strip():

    question = question.strip()

    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):

        try:
            with st.spinner(
                "CoviScope AI is analysing your question..."
            ):
                answer = ask_ai(
                    question,
                    df,
                    api_key,
                    st.session_state["chat"]
                )

            st.write(answer)

        except Exception:
            st.error(
                "The AI Assistant is currently unable "
                "to respond. Please check your internet "
                "connection and API configuration, "
                "then try again."
            )

        else:
            st.session_state["chat"] += [
                {
                    "role": "user",
                    "content": question
                },
                {
                    "role": "assistant",
                    "content": answer
                }
            ]

            st.rerun()

# ==============================
# FOOTER
# ==============================

st.markdown(
    """
    <div class="ai-footer">
        CoviScope AI | Responses are based on the stored
        COVID-19 dataset. Results are calculated directly
        from dataset records, but AI interpretations may
        occasionally be inaccurate. Always verify important
        information against the original dataset.
        No live external data or medical advice is provided.
    </div>
    """,
    unsafe_allow_html=True
)
