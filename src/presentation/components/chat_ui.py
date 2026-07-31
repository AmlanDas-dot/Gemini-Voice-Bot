"""
Chat UI Component for the Streamlit Presentation Layer.

This module provides the reusable visual component for rendering the text-based 
chat interface. It strictly decouples the UI from the business logic by relying 
exclusively on the StateManager and the injected ChatUseCase. No LLM APIs or 
audio processing libraries are imported directly here.
"""

import streamlit as st

from src.application.chat_usecase import ChatUseCase
from src.domain.models import ChatRequest, Message, Role
from src.infrastructure.audio.whisper_stt import WhisperSTTProvider
from src.presentation.components.audio_ui import render_audio_input
from src.presentation.state_manager import StateManager
from src.utils.logger import logger


def render_chat(chat_usecase: ChatUseCase, stt_provider: WhisperSTTProvider) -> None:
    """
    Renders the chat interface, displays conversation history, and handles 
    user text and audio input.
    
    Args:
        chat_usecase: The injected application use case for processing chat requests.
        stt_provider: The injected infrastructure adapter for Speech-to-Text.
    """
    # 1. Render all historical messages from the session state
    history = StateManager.get_history()
    for i, msg in enumerate(history):
        # Distinguish user and assistant visually using standard emojis
        avatar = "🧑‍💻" if msg.role == Role.USER else "🤖"
        
        with st.chat_message(msg.role.value, avatar=avatar):
            st.markdown(msg.content)
            
            # Render audio if the message has an associated TTS file
            if msg.audio_path:
                try:
                    # Read bytes explicitly to bypass Streamlit absolute path security restrictions
                    with open(msg.audio_path, "rb") as f:
                        audio_bytes = f.read()
                        
                    # Only autoplay the very last message in the history to create a seamless voice-to-voice feel
                    is_latest = (i == len(history) - 1)
                    st.audio(audio_bytes, format="audio/mp3", autoplay=is_latest)
                except Exception as e:
                    logger.error(f"UI failed to load audio file from cache: {e}")
                    st.error("Audio playback is currently unavailable for this message.")

    # 2. Handle new user input (Text or Voice)
    # The standard Streamlit chat_input widget naturally sticks to the bottom
    prompt_text = st.chat_input("Type your message here...")
    
    # Render the microphone button UI component
    prompt_audio = render_audio_input(stt_provider)
    
    # Unify the input source (process whichever method the user interacted with)
    prompt = prompt_text or prompt_audio
    
    if prompt:
        # Construct the domain model for the user's input
        user_message = Message(role=Role.USER, content=prompt)
        
        # Update the state with the user's message immediately
        StateManager.append_message(user_message)
        
        # Optimistically render the user's message to the UI instantly
        # (avoiding UI freeze while waiting for the LLM network call)
        with st.chat_message(Role.USER.value, avatar="🧑‍💻"):
            st.markdown(user_message.content)
            
        # 3. Prepare the request payload for the Application Layer
        conversation = StateManager.get_conversation()
        request = ChatRequest(conversation=conversation)
        
        # 4. Delegate to the Application Layer Use Case
        # Display a spinner to indicate network activity
        with st.spinner("Gemini is thinking..."):
            try:
                # The UseCase strictly handles the provider interaction and automatically 
                # appends the AI's response to the conversation object in-memory.
                response = chat_usecase.execute(request)
                
                logger.debug(f"Received AI response containing {len(response.message.content)} characters.")
                
                # Force Streamlit to rerun the script from the top.
                # This ensures the entire component tree is perfectly synced with the 
                # new Conversation state, automatically rendering the AI's response 
                # in the historical loop above.
                st.rerun()
                
            except Exception as e:
                # Graceful degradation: Log securely, notify user safely.
                logger.error(f"UI caught an error during ChatUseCase execution: {e}", exc_info=True)
                st.error(f"An error occurred while generating a response: {str(e)}")
