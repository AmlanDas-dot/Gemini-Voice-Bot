import streamlit as st
import os
import sys

sys.path.insert(0, os.path.abspath(r"D:\Ishvaratech\Task 3\Amlan Amrit Das_Python_29-07\GeminiVoiceBot"))

from src.presentation.state_manager import StateManager
from src.domain.models import Message, Role

st.title("Test UI")

StateManager.initialize()
history = StateManager.get_history()

st.write("History length:", len(history))
for i, msg in enumerate(history):
    st.write(f"Message {i}: {msg.content}")
    st.write(f"Audio Path: {msg.audio_path}")

if st.button("Add Assistant Message with Audio"):
    msg = Message(role=Role.ASSISTANT, content="Hello with audio", audio_path="dummy.mp3")
    # Simulate ChatUseCase behavior: mutate without calling append_message
    StateManager.get_conversation().messages.append(msg)
    st.rerun()
