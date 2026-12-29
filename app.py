import os

import streamlit as st

st.set_page_config(page_title="The Grand Pavilion", page_icon="🍽️")

try:  # Streamlit Cloud keeps the key in "Secrets"
    for name in ("GROQ_API_KEY", "MODEL_NAME"):
        if name in st.secrets:
            os.environ[name] = st.secrets[name]
except FileNotFoundError:  # no secrets file: Colab or local run
    pass

from agent import Session, chat  # imported after the key is set

st.title("🍽️ The Grand Pavilion")
st.caption("Menu questions, delivery orders, table bookings and complaints. English or Roman Urdu.")

if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY is not set. See README.")
    st.stop()

state = st.session_state
state.setdefault("session", Session())
state.setdefault("history", [])
state.setdefault("messages", [])

with st.sidebar:
    st.subheader("Your IDs")
    ids_box = st.empty()
    if st.button("New chat"):
        st.session_state.clear()
        st.rerun()

for role, text, events in state.messages:
    with st.chat_message(role):
        st.markdown(text)
        for event in events:
            st.success(event)

if prompt := st.chat_input("Type your message..."):
    state.messages.append(("user", prompt, []))
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("..."):
            try:
                reply, state.history = chat(state.session, prompt, state.history)
            except Exception as e:  # rate limit, network, wrong key
                print("Agent error:", repr(e))
                reply = "Sorry, I could not reach the AI service. Please try again in a minute."
        st.markdown(reply)
        events = list(state.session.events)  # IDs come from code, not from model text
        for event in events:
            st.success(event)
    state.messages.append(("assistant", reply, events))

with ids_box.container():
    found = [e for _, _, events in state.messages for e in events]
    st.write("\n\n".join(found) if found else "No order or booking yet.")
