"""
Streamlit chat UI for the GenAI tool-using agent.

Run with:
    streamlit run app/streamlit_app.py
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st

from src.agent import Agent

st.set_page_config(page_title="GenAI Agent", page_icon="🤖", layout="centered")
st.title("🤖 GenAI Tool-Using Agent")
st.caption("Backed by Claude or OpenAI, with calculator, web search, and file tools.")

if "agent" not in st.session_state:
    try:
        st.session_state.agent = Agent()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

if "history" not in st.session_state:
    st.session_state.history = []  # native provider messages

if "display_messages" not in st.session_state:
    st.session_state.display_messages = []  # [(role, text)]

for role, text in st.session_state.display_messages:
    with st.chat_message(role):
        st.markdown(text)

prompt = st.chat_input("Ask me anything — I can search the web and do math...")

if prompt:
    st.session_state.display_messages.append(("user", prompt))
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = st.session_state.agent.run(prompt, history=st.session_state.history)
        st.markdown(result.answer)

        with st.expander("🔍 Agent trace (tool calls & reasoning)"):
            for step in result.trace:
                if step["type"] == "text":
                    st.markdown(f"**Model:** {step['content']}")
                elif step["type"] == "tool_call":
                    st.code(f"→ {step['name']}({step['input']})", language="python")
                elif step["type"] == "tool_result":
                    st.code(f"← {step['output']}", language="text")

    st.session_state.display_messages.append(("assistant", result.answer))
    st.session_state.history = st.session_state.history + [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": result.answer},
    ]

with st.sidebar:
    st.subheader("Session")
    if st.button("Clear conversation"):
        st.session_state.history = []
        st.session_state.display_messages = []
        st.rerun()
    st.markdown("---")
    st.markdown(
        "**Tools available:**\n- `calculate`\n- `web_search`\n- `read_file`\n- `list_files`"
    )
