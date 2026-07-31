"""
State Manager for the Streamlit Presentation Layer.

This module isolates all interactions with Streamlit's `st.session_state`.
By centralizing state management here, we decouple the core application layers 
and UI components from the raw, untyped session dictionary. This provides strict 
type safety and explicit lifecycle control over conversations and temporary media.
"""

from typing import List, Optional

import streamlit as st

from src.domain.models import Conversation, Message
from src.utils.logger import logger


class StateManager:
    """
    Wrapper around Streamlit's session_state to securely manage the lifecycle 
    of the chat conversation and audio buffers across UI reruns.
    """

    # Define session state keys as class constants to avoid magic string bugs
    KEY_CONVERSATION = "conversation"
    KEY_STT_AUDIO_BYTES = "stt_audio_bytes"
    KEY_TTS_AUDIO_PATH = "tts_audio_path"
    
    @classmethod
    def initialize(cls) -> None:
        """
        Initializes the required session state variables if they do not exist.
        This must be called at the very top of the main app.py before rendering UI.
        """
        if cls.KEY_CONVERSATION not in st.session_state:
            logger.debug("Initializing new Conversation in Streamlit session_state.")
            st.session_state[cls.KEY_CONVERSATION] = Conversation()
            
        if cls.KEY_STT_AUDIO_BYTES not in st.session_state:
            st.session_state[cls.KEY_STT_AUDIO_BYTES] = None
            
        if cls.KEY_TTS_AUDIO_PATH not in st.session_state:
            st.session_state[cls.KEY_TTS_AUDIO_PATH] = None

    @classmethod
    def clear_chat(cls) -> None:
        """
        Clears the entire conversation history and resets all audio state.
        Effectively instantiates a brand new Conversation session for the user.
        """
        logger.info("User requested to clear chat history. Resetting state.")
        st.session_state[cls.KEY_CONVERSATION] = Conversation()
        cls.reset_audio()

    @classmethod
    def append_message(cls, message: Message) -> None:
        """
        Appends a newly generated or received Domain Message to the active Conversation.
        
        Args:
            message: The Domain Message object to append.
        """
        conversation: Conversation = st.session_state[cls.KEY_CONVERSATION]
        conversation.messages.append(message)
        
        # Explicit reassignment forces Streamlit to recognize the mutation securely
        st.session_state[cls.KEY_CONVERSATION] = conversation

    @classmethod
    def get_history(cls) -> List[Message]:
        """
        Retrieves the chronologically ordered list of messages in the current session.
        
        Returns:
            A list of Domain Message objects.
        """
        conversation: Conversation = st.session_state.get(cls.KEY_CONVERSATION, Conversation())
        return conversation.messages

    @classmethod
    def get_conversation(cls) -> Conversation:
        """
        Retrieves the full active Conversation object (required by the ChatUseCase).
        
        Returns:
            The Conversation Domain model.
        """
        return st.session_state.get(cls.KEY_CONVERSATION, Conversation())

    @classmethod
    def reset_audio(cls) -> None:
        """
        Clears temporary audio buffers (STT microphone uploads and TTS file outputs).
        This is critical to prevent old audio clips from incorrectly auto-replaying 
        when Streamlit triggers a UI rerun.
        """
        st.session_state[cls.KEY_STT_AUDIO_BYTES] = None
        st.session_state[cls.KEY_TTS_AUDIO_PATH] = None
        logger.debug("Cleared audio buffers from Streamlit session state.")
        
    @classmethod
    def set_stt_audio(cls, audio_bytes: bytes) -> None:
        """Stores captured microphone audio bytes in the session securely."""
        st.session_state[cls.KEY_STT_AUDIO_BYTES] = audio_bytes
        
    @classmethod
    def get_stt_audio(cls) -> Optional[bytes]:
        """Retrieves captured microphone audio from the session."""
        return st.session_state.get(cls.KEY_STT_AUDIO_BYTES)
        
    @classmethod
    def set_tts_audio_path(cls, path: str) -> None:
        """Stores the absolute/relative file path of generated AI speech in the session."""
        st.session_state[cls.KEY_TTS_AUDIO_PATH] = path
        
    @classmethod
    def get_tts_audio_path(cls) -> Optional[str]:
        """Retrieves the file path of generated AI speech from the session."""
        return st.session_state.get(cls.KEY_TTS_AUDIO_PATH)
