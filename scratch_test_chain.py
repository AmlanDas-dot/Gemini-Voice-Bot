import sys
import os
import logging

sys.path.insert(0, os.path.abspath(r"D:\Ishvaratech\Task 3\Amlan Amrit Das_Python_29-07\GeminiVoiceBot"))

from src.application.chat_usecase import ChatUseCase
from src.infrastructure.audio.edge_tts import EdgeTTSProvider
from src.infrastructure.llm.gemini_provider import GeminiProvider
from src.domain.models import ChatRequest, Conversation, Message, Role

# Setup logging to see what happens
logging.basicConfig(level=logging.DEBUG)

def test_full_chain():
    # 1. Setup providers
    print("Setting up providers...")
    llm_provider = GeminiProvider()
    tts_provider = EdgeTTSProvider()
    use_case = ChatUseCase(llm_provider=llm_provider, tts_provider=tts_provider)
    
    # 2. Setup conversation
    print("Setting up conversation...")
    conv = Conversation()
    msg = Message(role=Role.USER, content="Hello, please reply with a short greeting.")
    conv.messages.append(msg)
    
    req = ChatRequest(conversation=conv)
    
    # 3. Execute
    print("Executing use case...")
    try:
        resp = use_case.execute(req)
        print("\n--- RESULTS ---")
        print(f"Response text: {resp.message.content}")
        print(f"Response audio path: {resp.message.audio_path}")
        
        if resp.message.audio_path and os.path.exists(resp.message.audio_path):
            print(f"Audio file exists! Size: {os.path.getsize(resp.message.audio_path)} bytes")
        else:
            print("Audio file DOES NOT EXIST or audio_path is None")
            
        print(f"Is message in conv? {resp.message in conv.messages}")
        print(f"Conv last message audio path: {conv.messages[-1].audio_path}")
        
    except Exception as e:
        print(f"Failed with error: {e}")

if __name__ == "__main__":
    test_full_chain()
