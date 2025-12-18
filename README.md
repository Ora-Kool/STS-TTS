# STT-TTS Audio Intelligence (DEMO)

This is a minimal project that accepts audio and reply back with audio using [Fast-Whisper](https://github.com/SYSTRAN/faster-whisper). 

**Update:** Includes a fully local conversational loop using **Ollama** (for LLM), **gTTS** (for TTS), and **Local Microphone Recording**.

## Prerequisites

1.  **System Dependencies**
    - `ffmpeg` (for audio conversion)
    - `portaudio` (required for sounddevice on some systems, usually built-in on Mac but `brew install portaudio` if issues arise)
    
    ```bash
    brew install ffmpeg portaudio
    ```

2.  **Ollama**
    Ensure Ollama is running (`ollama serve`).

3.  **Python Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

## Running the API

```bash
uvicorn main:app --reload
```
Available at `http://127.0.0.1:8000`.

## Endpoints

### 1. Start Conversation (Phone Call Mode)
`POST /call`
*   **Triggers the continuous loop.**
*   The server will listen to you.
*   When you stop speaking, it replies.
*   Then it effectively listens again.
*   If you say nothing for a while, it says "I am hanging up right now" and ends.

```bash
curl -N -X POST "http://127.0.0.1:8000/call"
```
*Use `-N` (no buffer) to see the logs stream in as the conversation happens.*

### Other Endpoints
- `POST /transcribe`: File -> Text
- `POST /converse`: File -> Audio Reply
- `POST /listen`: Single turn listen (5s) -> Reply
