"""
Centralized logging configuration for the Gemini Voice Chatbot.

This module provides a production-ready, thread-safe singleton logger.
It configures both console output and a rotating file handler based
on the application settings.
"""

import logging
import sys
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src.config.settings import settings

# Thread lock to ensure the logger's handlers are only configured once 
# in highly concurrent environments (like Streamlit's multi-threading).
_logger_lock = threading.Lock()
_logger_initialized = False

def get_logger(name: str = "GeminiVoiceBot") -> logging.Logger:
    """
    Retrieves or initializes a thread-safe, singleton logger.
    
    Args:
        name: The name of the logger instance.
        
    Returns:
        A configured logging.Logger instance.
    """
    global _logger_initialized
    
    # logging.getLogger inherently returns a singleton for a given name
    logger = logging.getLogger(name)
    
    with _logger_lock:
        # Check if handlers have already been attached to prevent duplicate logs
        if not _logger_initialized:
            # Map the string log level from settings to the actual logging constant
            log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
            logger.setLevel(log_level)
            
            # Prevent log propagation to the root logger to avoid duplicate output
            logger.propagate = False
            
            # Standard production formatter
            formatter = logging.Formatter(
                fmt="%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S"
            )
            
            # 1. Console Handler (outputs to stdout for Docker/Streamlit visibility)
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(log_level)
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
            
            # 2. Rotating File Handler (prevents the log file from growing infinitely)
            try:
                # Ensure the path is absolute relative to the project root
                project_root = Path(__file__).resolve().parent.parent.parent
                log_file_path = project_root / settings.log_file
                
                # Double-check directory exists (settings.py should have already created it)
                log_file_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Max 5MB per file, keep last 3 backups
                file_handler = RotatingFileHandler(
                    filename=str(log_file_path),
                    maxBytes=5 * 1024 * 1024,
                    backupCount=3,
                    encoding="utf-8"
                )
                file_handler.setLevel(log_level)
                file_handler.setFormatter(formatter)
                logger.addHandler(file_handler)
            except Exception as e:
                # Fallback gracefully if file logging fails (e.g., read-only filesystem)
                logger.warning(f"Failed to configure RotatingFileHandler. Logging to console only. Error: {e}")
            
            _logger_initialized = True
            logger.debug(f"Logger '{name}' initialized successfully at level {settings.log_level}.")
            
    return logger

# Pre-initialize a default application-wide logger for convenient importing.
# Other modules can simply do: `from src.utils.logger import logger`
logger = get_logger()
