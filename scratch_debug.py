import sys
import os
from pydantic import __version__ as pydantic_version

# Add the project root to sys.path so we can import src
sys.path.insert(0, os.path.abspath(r"D:\Ishvaratech\Task 3\Amlan Amrit Das_Python_29-07\GeminiVoiceBot"))

from src.domain.models import Conversation, Message, Role, ChatRequest

print(f"Pydantic version: {pydantic_version}")

# 1. Create a conversation
conv = Conversation()
msg1 = Message(role=Role.USER, content="Hello")
conv.messages.append(msg1)

# 2. Put it in ChatRequest
req = ChatRequest(conversation=conv)

# 3. Are they the exact same object in memory?
print(f"Same Conversation instance? {conv is req.conversation}")
print(f"Same messages list instance? {conv.messages is req.conversation.messages}")

# 4. Mutate request's conversation
msg2 = Message(role=Role.ASSISTANT, content="Hi there", audio_path="audio.mp3")
req.conversation.messages.append(msg2)

# 5. Check if the original conversation was mutated
print(f"Length of original conv messages: {len(conv.messages)}")
print(f"Has audio_path in original? {conv.messages[-1].audio_path if len(conv.messages) > 1 else 'N/A'}")
