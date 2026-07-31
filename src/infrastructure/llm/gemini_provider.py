"""
Infrastructure layer implementation of the LLM provider using Google's Gemini API.

This module acts as the concrete adapter for interacting with the `google-genai` SDK.
It relies exclusively on domain models for input/output, ensuring no infrastructure 
specifics (like Gemini's unique `types.Content` structures) bleed into the application layer.
"""

from typing import List

from google import genai
from google.genai import types
from google.genai.errors import APIError

from src.config.settings import settings
from src.config.system_prompt import SYSTEM_PROMPT
from src.domain.models import ChatRequest, ChatResponse, Message, Role
from src.utils.logger import logger


class GeminiProvider:
    """
    Concrete implementation of the LLM Provider using Google Gemini.
    """

    def __init__(self) -> None:
        """
        Initializes the Gemini client using the API key from settings.
        Raises an immediate error if initialization fails (Fail-Fast).
        """
        try:
            # The client automatically picks up GEMINI_API_KEY from the environment,
            # but we explicitly pass it from our validated settings object for guaranteed safety.
            self.client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
            self.model_name = settings.gemini_model
            logger.debug(f"Initialized GeminiProvider targeting model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize the Gemini Client: {e}")
            raise RuntimeError(f"LLM initialization failed: {e}") from e

    def _map_to_gemini_contents(self, messages: List[Message]) -> List[types.Content]:
        """
        Maps Domain Message objects into the strictly typed format required by the 
        google-genai SDK.
        
        Args:
            messages: List of domain Message objects (the conversation history).
            
        Returns:
            A list of `types.Content` objects suitable for the Gemini API.
        """
        gemini_contents: List[types.Content] = []
        
        for msg in messages:
            # Skip SYSTEM messages in the main conversation history payload.
            # System instructions are injected separately via GenerateContentConfig.
            if msg.role == Role.SYSTEM:
                continue
                
            # Gemini strictly expects the assistant's role to be labelled as "model".
            # This mapping isolates that API quirk from our clean Domain layer.
            gemini_role = "model" if msg.role == Role.ASSISTANT else "user"
            
            content = types.Content(
                role=gemini_role,
                parts=[types.Part.from_text(text=msg.content)]
            )
            gemini_contents.append(content)
            
        return gemini_contents

    def generate_chat_response(self, request: ChatRequest) -> ChatResponse:
        """
        Sends the conversation history to Gemini and retrieves the generated response.
        
        Args:
            request: The ChatRequest DTO containing conversation context.
            
        Returns:
            A ChatResponse DTO containing the newly generated Domain Message.
            
        Raises:
            RuntimeError: If the API call fails or returns an invalid format.
            ValueError: If the conversation history is entirely empty.
        """
        logger.info(f"Generating Gemini response for conversation {request.conversation.id}")
        
        # Determine the system prompt (use override from request if provided, else use default config)
        system_instruction = request.system_prompt if request.system_prompt else SYSTEM_PROMPT
        
        # Configure the inference parameters
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            max_output_tokens=request.max_tokens,
            # Add default generation configurations here if needed (e.g. temperature=0.7)
        )
        
        # Map the clean domain history into Gemini's expected SDK format
        contents = self._map_to_gemini_contents(request.conversation.messages)
        
        if not contents:
            logger.error("Attempted to generate a response with an empty conversation history.")
            raise ValueError("Conversation history is empty; cannot generate a response.")

        try:
            logger.debug(f"Transmitting {len(contents)} historical messages to Gemini API.")
            
            # Execute the synchronous blocking network call
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=contents,
                config=config
            )
            
            if not response.text:
                logger.error("Gemini API succeeded but returned an empty text response.")
                raise ValueError("Gemini API returned an empty text response.")
                
            # Construct the clean domain model for the newly generated AI response
            ai_message = Message(
                role=Role.ASSISTANT,
                content=response.text
            )
            
            logger.info("Successfully received and parsed response from Gemini API.")
            
            # Map tokens used if available in the response metadata (optional enhancement)
            # tokens = response.usage_metadata.total_token_count if response.usage_metadata else None
            
            return ChatResponse(
                message=ai_message,
                tokens_used=None  
            )
            
        except APIError as e:
            # Catch specific Google API errors (e.g., Rate limits, API key failures)
            logger.error(f"Gemini API Error occurred: {e}", exc_info=True)
            raise RuntimeError(f"LLM Provider API Error: {e}") from e
        except Exception as e:
            # Catch unexpected serialization errors, network timeouts, etc.
            logger.error(f"Unexpected error during Gemini generation: {e}", exc_info=True)
            raise RuntimeError(f"Unexpected error communicating with Gemini: {e}") from e
