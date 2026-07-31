# Gemini Voice Chatbot

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Project Overview
A production-quality Voice Chatbot built with Python and Streamlit. This application allows users to interact with Google's Gemini AI using voice and text, featuring robust local Speech-to-Text (STT) and dynamic Text-to-Speech (TTS).

## Features
- **Text Chat**: Standard text-based communication with Gemini.
- **Speech-to-Text**: Voice input transcribed locally using Faster-Whisper.
- **Text-to-Speech**: AI responses converted to high-quality audio using Edge-TTS.
- **Voice-to-Voice**: Seamless end-to-end voice interactions.
- **Session History**: Persistent conversation memory within the active Streamlit session.
- **Clean Architecture**: Modular, decoupled layers designed for maximum scalability.

## Folder Structure
Follows Clean Architecture principles:
- `src/presentation/` - UI components and Streamlit routing.
- `src/application/` - Use cases and Interface definitions (Dependency Inversion).
- `src/infrastructure/` - External API adapters (Gemini, STT, TTS, Storage).
- `src/domain/` - Pydantic data models and custom exceptions.
- `src/config/` - Environment variables and system prompts.
- `tests/` - Automated unit and integration tests.

## Prerequisites
- **Python 3.12+**
- **FFmpeg**: Required by PyDub and Edge-TTS for audio validation and manipulation.

### Installing FFmpeg
**Windows:**
1. Download a pre-compiled Windows build from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/).
2. Extract the archive and add the `bin` folder to your system's Environment Variables (`PATH`).
3. Alternatively, install via Winget: `winget install ffmpeg`.

**Linux (Debian/Ubuntu):**
```bash
sudo apt update
sudo apt install ffmpeg
```

**macOS:**
```bash
brew install ffmpeg
```

## Installation

### 1. Clone the repository
```bash
git clone <repository-url>
cd GeminiVoiceBot
```

### 2. Virtual Environment Setup
```bash
python -m venv .venv

# Activate on Windows
.venv\Scripts\activate

# Activate on Linux/macOS
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
# Install runtime dependencies
pip install -r requirements.txt

# Install development dependencies (Testing, Linting, Typing)
pip install -r requirements-dev.txt
```

### 4. Environment Variables
Copy the example environment file and add your credentials:
```bash
cp .env.example .env
```
Ensure you provide a valid Google Gemini API Key inside `.env`.

## Running the Application
Execute the Streamlit application from the root directory:
```bash
streamlit run app.py
```

## Running Tests and Linters
Execute the pytest suite:
```bash
pytest
```
Run linters and formatters:
```bash
ruff check .
mypy src/
black --check .
```

## Troubleshooting
- **FileNotFoundError for FFmpeg**: Ensure FFmpeg is correctly added to your system PATH, or define `FFMPEG_BINARY_PATH` in your `.env` file.
- **Microphone Not Detected**: Ensure your browser has granted microphone permissions to Streamlit (requires HTTPS in production or `localhost` in development).

## Deployment Notes
When deploying to cloud platforms (Streamlit Community Cloud, Heroku, Docker), ensure:
1. `requirements.txt` (not `-dev.txt`) is used.
2. The server has FFmpeg installed (e.g., via `packages.txt` in Streamlit Cloud or an `apt-get` Dockerfile command).
3. Environment variables are set securely in the host's secret manager, not in the repository.

## Future Improvements
- Add PostgreSQL/SQLite for persistent cross-session chat history.
- Implement user authentication (OAuth/JWT).
- Support multiple LLM providers (Claude, OpenAI) via the existing Interface layer.
- Generate real-time video avatars matching the TTS audio.

## Contributing
Contributions are welcome. Please ensure you run `black`, `isort`, and `pytest` before submitting a Pull Request.

## License
MIT License. See `LICENSE` for more information.
