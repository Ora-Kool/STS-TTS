# Agora Layer for Triage Bot

This directory contains the logic to connect your **Core Whisper/LLM API** to **Agora Video/Audio Channels**.

## Architecture

1.  **Core API (Port 8000)**: Does the heavy lifting (Whisper transcribes, LLM thinks, TTS speaks).
2.  **Agora Layer (Port 8001)**: Acts as the "body" of the bot. It joins channels, listens for audio, hits the Core API, and plays back the response.

## Usage

1.  **Install Requirements**
    ```bash
    pip install -r requirements_agora.txt
    ```

2.  **Run the Agora Layer**
    ```bash
    python3 -m agora_layer.main_agora
    ```

3.  **To Start Triage (Simulate App Trigger)**
    When a patient calls:
    ```bash
    curl -X POST "http://localhost:8001/start_triage" \
         -H "Content-Type: application/json" \
         -d '{"channel_name": "doctor_visit_22", "patient_uid": 1234}'
    ```

## Important Note on SDK
The `bot_engine.py` currently uses a **Mock SDK class** because the official functions require binary compilation or Linux environment adjustments that might break your local Mac environment immediately. 

To make this "Real":
1.  Deploy to an Ubuntu server (AWS/DigitalOcean).
2.  Install `agora-python-sdk` or build the C++ wrapper.
3.  Replace the mock imports in `bot_engine.py` with real imports.
