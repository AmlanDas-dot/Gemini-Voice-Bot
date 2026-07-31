"""
Configuration module for the Gemini Voice Chatbot.

This module uses Pydantic V2 BaseSettings to load and validate environment variables
from the .env file. It also ensures that all required system directories exist
before the application starts, following the Fail-Fast principle.
"""

from pathlib import Path
from typing import Optional

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Attributes are automatically populated from the environment or a .env file.
    Pydantic handles type coercion, validation, and missing values automatically.
    """

    # ---------------------------------------------------------
    # Application Environment
    # ---------------------------------------------------------
    app_env: str = Field(
        default="development", 
        description="Application environment (e.g., development, staging, production)"
    )
    debug: bool = Field(
        default=False, 
        description="Enable debug mode for extended logging and tracebacks"
    )

    # ---------------------------------------------------------
    # API Credentials
    # ---------------------------------------------------------
    # SecretStr ensures the key is not accidentally printed or logged in plain text.
    gemini_api_key: SecretStr = Field(
        ..., 
        description="Google Gemini API Key (Required)"
    )

    # ---------------------------------------------------------
    # Model Configurations
    # ---------------------------------------------------------
    gemini_model: str = Field(
        default="gemini-2.5-flash", 
        description="Gemini model identifier to use for chat inference"
    )
    whisper_model: str = Field(
        default="base", 
        description="Faster Whisper model size (e.g., tiny, base, small)"
    )
    edge_tts_voice: str = Field(
        default="en-US-AriaNeural", 
        description="Edge-TTS voice identifier for spoken responses"
    )

    # ---------------------------------------------------------
    # Logging Configuration
    # ---------------------------------------------------------
    log_level: str = Field(
        default="INFO", 
        description="Logging level (e.g., DEBUG, INFO, WARNING, ERROR)"
    )
    log_file: str = Field(
        default="logs/app.log", 
        description="Relative path to the application log file"
    )

    # ---------------------------------------------------------
    # Application Config
    # ---------------------------------------------------------
    max_chat_history: int = Field(
        default=20, 
        ge=1, 
        description="Maximum number of conversation turns to keep in context"
    )

    # ---------------------------------------------------------
    # System Paths
    # ---------------------------------------------------------
    ffmpeg_binary_path: Optional[str] = Field(
        default=None, 
        description="Optional absolute path to FFmpeg executable if not in system PATH"
    )

    # ---------------------------------------------------------
    # Streamlit Server Configurations
    # ---------------------------------------------------------
    streamlit_server_port: int = Field(
        default=8501, 
        ge=1024, 
        le=65535,
        description="Port for the Streamlit web server"
    )
    streamlit_server_address: str = Field(
        default="localhost", 
        description="Bind address for the Streamlit web server"
    )

    # ---------------------------------------------------------
    # Pydantic Configuration
    # ---------------------------------------------------------
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Ignore environment variables that aren't defined in this class
    )

    # ---------------------------------------------------------
    # Validators
    # ---------------------------------------------------------
    @field_validator("gemini_api_key")
    @classmethod
    def validate_api_key(cls, v: SecretStr) -> SecretStr:
        """
        Validate that the API key is not empty or set to the default placeholder.
        Raises ValueError if invalid, failing fast on startup.
        """
        key = v.get_secret_value().strip()
        if not key or key == "your_gemini_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY is missing or invalid in the .env file. "
                "Please provide a valid Google Gemini API key."
            )
        return v
    
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Ensure the log level is a valid uppercase string."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper_v = v.upper().strip()
        if upper_v not in valid_levels:
            raise ValueError(f"Invalid log_level: '{v}'. Must be one of {valid_levels}")
        return upper_v

    # ---------------------------------------------------------
    # Properties
    # ---------------------------------------------------------
    @property
    def is_debug(self) -> bool:
        """
        Helper property returning True if the application is in debug mode
        or running in a development environment.
        """
        return self.debug or self.app_env.lower() == "development"

    # ---------------------------------------------------------
    # Initialization Hooks
    # ---------------------------------------------------------
    def ensure_directories(self) -> None:
        """
        Ensure all required runtime directories exist before the application starts.
        
        Raises a RuntimeError immediately if permissions block directory creation.
        """
        # Determine the root directory of the project dynamically
        # __file__ is src/config/settings.py -> parent=config -> parent=src -> parent=root
        project_root = Path(__file__).resolve().parent.parent.parent
        
        required_dirs = [
            project_root / "logs",
            project_root / "uploads",
            project_root / "data" / "temp",
            project_root / "data" / "cache",
        ]
        
        for path in required_dirs:
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                raise RuntimeError(
                    f"Failed to create required system directory: '{path}'. "
                    f"Check file permissions. Error: {e}"
                ) from e


# =====================================================================
# Singleton Instance
# =====================================================================
# Instantiate the settings globally. By exporting `settings`, other modules
# can safely import it without re-parsing the .env file or duplicating validation logic.
try:
    settings = Settings()
    # Enforce directory creation immediately upon module initialization
    settings.ensure_directories()
except Exception as e:
    # A failure here means the application cannot run safely.
    # We raise an explicit RuntimeError to prevent Streamlit from launching in a broken state.
    raise RuntimeError(f"Application configuration failed to initialize: {e}") from e
