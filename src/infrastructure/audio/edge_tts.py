"""
Text-to-Speech provider utilizing Microsoft Edge TTS.

This module acts as an Infrastructure adapter for generating spoken audio.
It uses `asyncio` internally to interact with the asynchronous `edge-tts` library 
but purposefully exposes a synchronous blocking interface to the application layer,
making it seamlessly compatible with Streamlit's synchronous execution model.
"""

import asyncio
from pathlib import Path
from uuid import uuid4

import edge_tts
from pydub import AudioSegment

from src.config.settings import settings
from src.domain.models import AudioResponse
from src.utils.logger import logger


class EdgeTTSProvider:
    """
    Concrete implementation of a Text-to-Speech (TTS) provider 
    using the edge-tts library.
    """

    def __init__(self) -> None:
        """
        Initializes the TTS provider with the voice configured in settings.
        Ensures the caching directory exists before attempting any generation.
        """
        self.voice = settings.edge_tts_voice
        
        # Calculate the absolute project root dynamically
        # __file__ -> audio -> infrastructure -> src -> project_root
        project_root = Path(__file__).resolve().parent.parent.parent.parent
        self.cache_dir = project_root / "data" / "cache"
        
        # Double check directory exists (Fail-safe, normally handled by settings)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        logger.debug(f"Initialized EdgeTTSProvider with voice '{self.voice}'. Target: {self.cache_dir}")

    async def _generate_async(self, text: str, output_path: str) -> None:
        """
        Asynchronous helper to interface directly with the edge-tts library.
        
        Args:
            text: The plain text to synthesize.
            output_path: Absolute string path where the final MP3 will be saved.
            
        Raises:
            Exception: Propagates any network or synthesis failures.
        """
        communicate = edge_tts.Communicate(text, self.voice)
        await communicate.save(output_path)

    def generate_speech(self, text: str) -> AudioResponse:
        """
        Synchronously generates an MP3 audio file from the provided text.
        
        Args:
            text: The text to be spoken.
            
        Returns:
            An AudioResponse DTO containing the absolute file path and duration.
            
        Raises:
            ValueError: If the input text is entirely empty.
            RuntimeError: If the TTS generation network call fails.
        """
        if not text or not text.strip():
            logger.warning("Attempted to generate speech from empty text.")
            raise ValueError("Cannot generate speech from empty text.")

        # Generate a unique, collision-proof filename using UUID4
        # This guarantees multiple users won't overwrite each other's audio in the cache
        filename = f"{uuid4().hex}.mp3"
        output_path = self.cache_dir / filename
        str_path = str(output_path)

        logger.info(f"Generating TTS for {len(text)} characters. Saving to: {filename}")

        try:
            # Block the current thread while the async network operation completes.
            # This is entirely safe and expected in Streamlit applications.
            asyncio.run(self._generate_async(text, str_path))
            
            # Verify the file was actually written to disk successfully
            if not output_path.exists() or output_path.stat().st_size == 0:
                raise RuntimeError("edge-tts succeeded but the output audio file is missing or 0 bytes.")
                
            # Calculate actual audio duration using PyDub for the DTO
            try:
                audio_segment = AudioSegment.from_mp3(str_path)
                duration_seconds = len(audio_segment) / 1000.0
            except Exception as e:
                logger.warning(f"Failed to calculate audio duration with PyDub: {e}")
                duration_seconds = 0.0
                
            logger.debug(f"Successfully generated TTS audio (Length: {duration_seconds:.1f}s)")
            
            return AudioResponse(
                text=text,
                file_path=str_path,
                duration_seconds=duration_seconds
            )
            
        except Exception as e:
            # Catch all network connectivity issues, Microsoft API rejections, etc.
            logger.error(f"Unexpected error during TTS generation: {e}", exc_info=True)
            raise RuntimeError(f"TTS generation failed: {e}") from e
