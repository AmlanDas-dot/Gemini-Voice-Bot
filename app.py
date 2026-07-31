"""
Main entry point for the Gemini Voice Chatbot Streamlit application.

This module acts as the Composition Root of the application. It initializes
configuration, sets up the Streamlit UI shell (sidebar, title), wires up
dependencies (Providers -> UseCases), and delegates rendering to the 
isolated presentation components.

It strictly adheres to Clean Architecture by containing absolutely no 
business logic or direct SDK interactions (no google-genai, Whisper, etc.).
"""

import streamlit as st

# Import configuration and logging first to ensure they initialize properly
from src.config.settings import settings
from src.utils.logger import logger

# Import Clean Architecture layers
from src.application.chat_usecase import ChatUseCase
from src.infrastructure.audio.edge_tts import EdgeTTSProvider
from src.infrastructure.audio.whisper_stt import WhisperSTTProvider
from src.infrastructure.llm.gemini_provider import GeminiProvider
from src.presentation.components.chat_ui import render_chat
from src.presentation.state_manager import StateManager


def setup_page() -> None:
    """Configures the global Streamlit page settings."""
    st.set_page_config(
        page_title="Gemini Voice Chatbot",
        page_icon="🎙️",
        layout="centered",
        initial_sidebar_state="expanded",
    )


def render_sidebar() -> None:
    """
    Builds the sidebar containing application metadata, active configuration,
    and the global 'Clear Chat' action.
    """
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Display active models (Read-only view of settings)
        st.markdown("**LLM Engine (Gemini):**")
        st.code(settings.gemini_model)
        
        st.markdown("**STT Engine (Whisper):**")
        st.code(settings.whisper_model)
        
        st.markdown("**TTS Voice (Edge):**")
        st.code(settings.edge_tts_voice)
        
        st.divider()
        
        # Clear Chat Action
        st.markdown("### Actions")
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            # Safely clear the session state via the StateManager
            StateManager.clear_chat()
            # Force a rerun to immediately wipe the screen
            st.rerun()
            
        st.divider()
        
        # Application Metadata
        st.caption(f"Environment: {settings.app_env.capitalize()}")
        st.caption(f"Debug Mode: {'On' if settings.is_debug else 'Off'}")
        st.caption("Architecture: Clean Architecture")


def main() -> None:
    """
    Main execution function. Orchestrates the application lifecycle, 
    injects dependencies, and handles catastrophic failures safely.
    """
    # 1. Initialize global UI configuration
    setup_page()
    
    try:
        # 2. Initialize Session State securely
        StateManager.initialize()
        
        # 3. Build the Application Shell
        st.title("🎙️ Gemini Voice Chatbot")
        st.markdown(
            "Welcome! Type a message below or use your microphone to chat with "
            "Google's Gemini AI. Responses are generated with high-quality Text-to-Speech."
        )
        render_sidebar()
        
        # 4. Dependency Injection Setup
        # Instantiate the Infrastructure providers and inject them.
        llm_provider = GeminiProvider()
        stt_provider = WhisperSTTProvider()
        tts_provider = EdgeTTSProvider()
        chat_usecase = ChatUseCase(llm_provider=llm_provider, tts_provider=tts_provider)
        
        # 5. Delegate rendering to the ChatUI component
        render_chat(chat_usecase=chat_usecase, stt_provider=stt_provider)
        
    except Exception as e:
        # 6. Global Exception Handler
        # Log the full stack trace securely to the server logs
        logger.error(f"Critical application failure: {e}", exc_info=True)
        
        # Display a safe, friendly error to the user without exposing sensitive backend details
        st.error(
            "A critical error occurred while loading the application. "
            "Please check the server logs or try again later."
        )
        
        # Only expose stack traces to the UI if explicitly running in debug mode
        if settings.is_debug:
            st.exception(e)


if __name__ == "__main__":
    # Log a single line on startup for monitoring and debugging purposes
    logger.info("Starting Streamlit application entry point...")
    main()
