"""
Speech-to-Text provider utilizing Faster-Whisper.

This module acts as an Infrastructure adapter for audio transcription.
It manages model loading efficiently via a class-level Singleton to avoid 
memory leaks and excessive initialization times. This is completely decoupled 
from Streamlit's UI caching mechanics, strictly adhering to Clean Architecture.
"""

import io
from pathlib import Path
from typing import BinaryIO, Optional, Union

from faster_whisper import WhisperModel

from src.config.settings import settings
from src.utils.logger import logger


class WhisperSTTProvider:
    """
    Concrete implementation of the Speech-To-Text (STT) provider 
    using the highly optimized CTranslate2 Faster-Whisper engine.
    """

    # Class-level variable to hold the loaded model as a Singleton.
    # Ensures the heavy AI model is loaded exactly once per worker process,
    # preventing memory bloat on every new transcription request.
    _model: Optional[WhisperModel] = None

    def __init__(self) -> None:
        """
        Initializes the provider. 
        Automatically loads the model into memory the very first time it's instantiated.
        """
        self.model_size = settings.whisper_model
        self._load_model_if_needed()

    @classmethod
    def _load_model_if_needed(cls) -> None:
        """
        Lazily instantiates the WhisperModel exactly once.
        """
        if cls._model is None:
            logger.info(f"Loading Faster-Whisper model '{settings.whisper_model}' into memory. This may take a moment...")
            try:
                # Force CPU execution to prevent missing CUDA DLL errors (cublas64_12.dll) on Windows.
                # The 'base' model runs extremely fast on modern CPUs, especially with int8 quantization.
                cls._model = WhisperModel(
                    model_size_or_path=settings.whisper_model,
                    device="cpu",
                    compute_type="int8"
                )
                logger.debug("Faster-Whisper model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load Faster-Whisper model: {e}", exc_info=True)
                raise RuntimeError(f"STT Model Initialization Error: {e}") from e

    def transcribe(self, audio_source: Union[str, Path, bytes]) -> str:
        """
        Transcribes speech to text from various input sources.
        
        Args:
            audio_source: Can be an absolute file path (str/Path) or raw audio bytes 
                          (e.g., directly from a Streamlit mic recorder).
            
        Returns:
            The transcribed text as a single plain string.
            
        Raises:
            ValueError: If the audio source is empty or completely invalid.
            FileNotFoundError: If the provided path does not exist.
            RuntimeError: If the transcription process fails internally.
        """
        # 1. Immediate validation (Fail-Fast)
        if not audio_source:
            logger.warning("Attempted transcription with an empty audio source.")
            raise ValueError("Audio source cannot be empty.")
            
        # 2. Format adaptation
        # faster-whisper `transcribe` strictly accepts a file path (str) or a BinaryIO object.
        input_data: Union[str, BinaryIO]
        
        if isinstance(audio_source, (str, Path)):
            path = Path(audio_source)
            if not path.exists():
                logger.error(f"Audio file not found: {path}")
                raise FileNotFoundError(f"Audio file does not exist: {path}")
            
            # Reject completely empty 0-byte files
            if path.stat().st_size == 0:
                logger.warning(f"Audio file {path} is empty (0 bytes).")
                raise ValueError(f"Audio file {path} contains no data.")
                
            input_data = str(path)
            logger.debug(f"Starting transcription for file: {path}")
            
        elif isinstance(audio_source, bytes):
            # Reject empty byte arrays
            if len(audio_source) == 0:
                logger.warning("Audio bytes array is completely empty.")
                raise ValueError("Audio bytes cannot be empty.")
                
            input_data = io.BytesIO(audio_source)
            logger.debug(f"Starting transcription for {len(audio_source)} bytes of raw audio data.")
            
        else:
            raise TypeError(f"Unsupported audio source type provided: {type(audio_source)}")

        # 3. Model Execution
        try:
            # We enforce `self._model` exists via initialization, but type checkers appreciate explicitly verifying it.
            if self._model is None:
                raise RuntimeError("Whisper model was lost or not loaded properly.")

            # Perform the transcription. 
            # beam_size=5 is the recommended standard for solid accuracy without excessive compute overhead.
            segments, info = self._model.transcribe(input_data, beam_size=5)
            
            # NOTE: `segments` is a generator. We MUST iterate through it to actually trigger the C++ decoding engine.
            transcription = "".join([segment.text for segment in segments]).strip()
            
            if not transcription:
                # We do not raise an error here because ambient noise resulting in no words
                # is a valid, expected real-world outcome.
                logger.info("Whisper model detected audio but returned an empty transcription (likely silence/noise).")
                return ""
                
            logger.info(
                f"Transcription complete. Language detected: '{info.language}' "
                f"(Probability: {info.language_probability:.2f})"
            )
            
            return transcription
            
        except ValueError as e:
            # Specifically captures decoding errors (e.g., passing a corrupt MP3/WAV that ffmpeg cannot read)
            logger.error(f"Invalid audio format provided to Whisper: {e}")
            raise ValueError(f"Failed to decode audio. Please ensure the format is supported. Error: {e}") from e
            
        except Exception as e:
            # Catch-all for CUDA failures, Out-Of-Memory errors, etc.
            logger.error(f"Unexpected error during transcription: {e}", exc_info=True)
            raise RuntimeError(f"Transcription failed unexpectedly: {e}") from e
