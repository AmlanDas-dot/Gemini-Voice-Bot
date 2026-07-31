"""
Application layer Use Case for orchestrating Chat interactions.

This module enforces business rules (such as truncating conversation history)
and coordinates between the Domain models and the Infrastructure LLM provider.
It is entirely decoupled from the UI (Streamlit) and the specific LLM SDK (google-genai).
"""

from typing import Optional, Protocol

from src.config.settings import settings
from src.domain.models import AudioResponse, ChatRequest, ChatResponse, Conversation
from src.utils.logger import logger


# Define a Protocol (Interface) to adhere strictly to the Dependency Inversion Principle.
# This ensures the Use Case only depends on abstractions, making it highly unit-testable.
class LLMProviderProtocol(Protocol):
    """Protocol defining the expected contract for any LLM Provider."""
    def generate_chat_response(self, request: ChatRequest) -> ChatResponse:
        ...


class TTSProviderProtocol(Protocol):
    """Protocol defining the expected contract for any TTS Provider."""
    def generate_speech(self, text: str) -> AudioResponse:
        ...


class ChatUseCase:
    """
    Orchestrates the chat flow: validating input, applying business rules,
    calling the LLM provider, and updating the conversation state.
    """

    def __init__(self, llm_provider: LLMProviderProtocol, tts_provider: Optional[TTSProviderProtocol] = None) -> None:
        """
        Initializes the use case with injected providers.
        
        Args:
            llm_provider: An infrastructure adapter that satisfies LLMProviderProtocol.
            tts_provider: An optional infrastructure adapter for generating speech.
        """
        self.llm_provider = llm_provider
        self.tts_provider = tts_provider
        logger.debug("ChatUseCase initialized with injected providers.")

    def _truncate_history(self, conversation: Conversation) -> None:
        """
        Enforces the MAX_CHAT_HISTORY business rule by truncating older messages.
        
        Args:
            conversation: The conversation object to mutate.
        """
        max_history = settings.max_chat_history
        current_len = len(conversation.messages)
        
        if current_len > max_history:
            logger.info(
                f"Truncating conversation {conversation.id} from "
                f"{current_len} to {max_history} messages."
            )
            # Keep the most recent `max_history` messages.
            conversation.messages = conversation.messages[-max_history:]

    def execute(self, request: ChatRequest) -> ChatResponse:
        """
        Executes the chat use case.
        
        Args:
            request: The validated ChatRequest DTO containing the conversation.
            
        Returns:
            A ChatResponse DTO containing the AI's reply.
            
        Raises:
            ValueError: If the request data is invalid.
            RuntimeError: If the LLM provider fails to generate a response.
        """
        logger.info(f"Executing ChatUseCase for conversation {request.conversation.id}")
        
        # 1. Validation
        if not request.conversation.messages:
            logger.warning("Attempted to execute ChatUseCase with empty conversation history.")
            raise ValueError("Cannot process chat request: Conversation history is empty.")

        # 2. Apply Business Rules: Truncate conversation history to save tokens
        self._truncate_history(request.conversation)

        # 3. Call the Infrastructure LLM Provider (Dependency Inversion)
        try:
            logger.debug("Delegating request to the LLM Provider...")
            response = self.llm_provider.generate_chat_response(request)
        except Exception as e:
            logger.error(f"LLM Provider failed during ChatUseCase execution: {e}", exc_info=True)
            # Re-raise as a generic application exception to shield the UI from provider specifics
            raise RuntimeError(f"Failed to generate AI response: {e}") from e

        # 4. Validation of Provider Output
        if not response.message or not response.message.content.strip():
            logger.error("LLM Provider returned an invalid or empty message content.")
            raise RuntimeError("LLM Provider returned an invalid response.")

        # 5. Generate TTS Audio for the AI's response (if provider is configured)
        if self.tts_provider:
            try:
                logger.debug("Delegating to TTS Provider for audio generation...")
                audio_res = self.tts_provider.generate_speech(response.message.content)
                response.message.audio_path = audio_res.file_path
                logger.info(f"Successfully generated TTS audio at {audio_res.file_path}")
            except Exception as e:
                # We do not crash the chat flow if TTS fails; it gracefully degrades to text-only.
                logger.error(f"TTS Provider failed to generate audio: {e}", exc_info=True)

        # 6. Maintain Conversation Object: Append the AI's new message
        logger.debug(f"Successfully generated AI response. Appending to conversation {request.conversation.id}.")
        request.conversation.messages.append(response.message)

        return response
