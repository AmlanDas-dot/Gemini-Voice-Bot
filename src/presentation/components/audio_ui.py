"""
Audio UI Component for the Streamlit Presentation Layer.

This module provides a reusable visual component for capturing microphone input
and transcribing it using the injected Speech-to-Text provider.
It strictly handles the audio-to-text workflow, operating completely decoupled 
from any LLM or Text-to-Speech logic.
"""

from typing import Optional

import streamlit as st
from streamlit_mic_recorder import mic_recorder

from src.infrastructure.audio.whisper_stt import WhisperSTTProvider
from src.utils.logger import logger


def render_audio_input(stt_provider: WhisperSTTProvider) -> Optional[str]:
    """
    Renders the microphone recording button, captures raw audio bytes, 
    and translates them into text using the STT provider.
    
    Args:
        stt_provider: The injected infrastructure adapter for Speech-to-Text.
        
    Returns:
        The transcribed text as a string if recording was successful.
        Returns None if no recording occurred, or if transcription failed.
    """
    # Use a container to group the microphone UI elements cleanly
    with st.container():
        st.markdown("##### 🎙️ Voice Input")
        
        # Render the microphone widget.
        # `just_once=True` is critical: it ensures the audio bytes are only yielded 
        # for a single Streamlit rerun immediately after the user stops recording.
        # Without this, Streamlit would infinitely re-transcribe the same old audio on every UI interaction.
        audio_info = mic_recorder(
            start_prompt="Click to Speak",
            stop_prompt="🛑 Recording in Progress (Click to Stop)",
            just_once=True,
            use_container_width=True,
            format="wav",
            key="global_mic_recorder_widget"
        )
        
        # When recording stops, the widget returns a dictionary containing the bytes
        if audio_info and "bytes" in audio_info:
            audio_bytes = audio_info["bytes"]
            
            if audio_bytes:
                logger.debug(f"Captured {len(audio_bytes)} bytes of raw audio from microphone.")
                
                # Provide a visual spinner to indicate that heavy STT processing is occurring
                with st.spinner("🎧 Transcribing audio with Whisper..."):
                    try:
                        # Delegate entirely to the Infrastructure layer without knowing anything about Whisper's internals
                        transcribed_text = stt_provider.transcribe(audio_source=audio_bytes)
                        
                        if transcribed_text:
                            logger.info(f"Successfully transcribed audio (Length: {len(transcribed_text)} chars)")
                            
                            # Provide immediate visual feedback to the user of what was recognized
                            st.success(f'**Heard:** "{transcribed_text}"')
                            
                            # Return the text so the parent orchestrator can feed it into the text chat pipeline
                            return transcribed_text
                        else:
                            st.warning("Could not detect any speech. Please try speaking clearer or closer to the microphone.")
                            
                    except ValueError as ve:
                        # Handle known validation errors (e.g. corrupt byte streams)
                        logger.warning(f"Audio validation failed during STT: {ve}")
                        st.error("Audio was corrupted or empty. Please try recording again.")
                        
                    except Exception as e:
                        # Handle catastrophic model failures (OOM, CUDA errors, etc)
                        logger.error(f"Critical error during STT audio transcription in UI: {e}", exc_info=True)
                        st.error("Failed to transcribe audio due to a system error. Please check the logs.")
                        
    return None
