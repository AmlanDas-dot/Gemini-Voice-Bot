import sys
import os

sys.path.insert(0, os.path.abspath(r"D:\Ishvaratech\Task 3\Amlan Amrit Das_Python_29-07\GeminiVoiceBot"))

from src.application.chat_usecase import ChatUseCase
from src.infrastructure.audio.edge_tts import EdgeTTSProvider
from src.infrastructure.llm.gemini_provider import GeminiProvider
from src.domain.models import ChatRequest, Conversation, Message, Role
from src.presentation.state_manager import StateManager
import streamlit as st

def debug_lifecycle():
    # Setup
    llm_provider = GeminiProvider()
    tts_provider = EdgeTTSProvider()
    chat_usecase = ChatUseCase(llm_provider=llm_provider, tts_provider=tts_provider)
    
    # 1. StateManager
    StateManager.initialize()
    conv = StateManager.get_conversation()
    
    # User message
    user_msg = Message(role=Role.USER, content="Hello")
    StateManager.append_message(user_msg)
    
    # 2. ChatUI request
    req_conv = StateManager.get_conversation()
    request = ChatRequest(conversation=req_conv)
    
    # 3. GeminiProvider.generate
    # We will simulate the execute flow to see where it breaks
    print("--- TRACING ---")
    
    try:
        response = chat_usecase.execute(request)
        
        print("1. ChatResponse object:")
        print(f"   Contains audio_path? {hasattr(response.message, 'audio_path')}")
        print(f"   Value: {response.message.audio_path}")
        
        # 4. Conversation
        print("2. Conversation (request):")
        print(f"   Last message audio_path: {request.conversation.messages[-1].audio_path}")
        
        # 5. StateManager
        print("3. StateManager:")
        print(f"   Last message audio_path: {StateManager.get_history()[-1].audio_path}")
        
    except Exception as e:
        print(f"Error during trace: {e}")

if __name__ == "__main__":
    debug_lifecycle()
