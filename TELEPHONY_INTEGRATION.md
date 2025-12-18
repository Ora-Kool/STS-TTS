# How to Intearete with Real Phone Calls (Telephony)

Currently, this project uses your **computer's microphone and speakers**. To make this work over a real **mobile phone call**, you need a bridge between the **Telephone Network (PSTN)** and your **Software (Internet)**.

Here is the standard architecture for implementing this:

## 1. The Architecture

```mermaid
[ Mobile Phone ] <---> [ Telephony Provider (Twilio/Vonage) ] <---> [ Our WebSocket Server ]
      (User)                     (The Bridge)                        (Brain: Whisper+LLM+TTS)
```

1.  **User** calls a phone number.
2.  **Twilio** answers the call.
3.  **Twilio** opens a **WebSocket** connection to your server and streams the raw audio.
4.  **Your Server** processes the audio and streams audio back.

## 2. Tools You Need

*   **Telephony Provider**: **Twilio** is the industry standard (specifically "Twilio Programmable Voice" + "Media Streams"). allow you to access the raw audio of a call in real-time.
*   **Public Server**: Your `localhost` API must be accessible to the internet (e.g., using **ngrok** for testing or deploying to AWS/DigitalOcean).
*   **WebSocket Endpoint**: You need to upgrade your HTTP API to handle WebSockets.

## 3. Implementation Steps

### Step A: The "Ear" (Replacing Microphone with WebSocket)
Instead of `sounddevice.rec()` (which reads from hardware mic), you read from a WebSocket stream.

**Twilio sends audio packet:**
```json
{
  "event": "media",
  "media": {
    "payload": "base64_encoded_mulaw_audio_chunk..."
  }
}
```

**Your Server:**
1.  Decodes base64.
2.  Buffers the audio chunks.
3.  Runs the exact same VAD (Voice Activity Detection) logic we wrote in `audio_recorder.py` on this buffer.
4.  When silence is detected, save buffer to `.wav` and send to Whisper.

### Step B: The "Brain" (Logic)
This part stays exactly the same!
*   `transcribe_audio(file)`
*   `generate_reply(text)`

### Step C: The "Voice" (Replacing Speakers with WebSocket)
Instead of `afplay/aplay` (playing on hardware speakers), you send the audio back over the WebSocket.

1.  Generate TTS audio (`reply.mp3`).
2.  Convert `reply.mp3` to `mulaw` format (specifically required by telephony).
3.  Base64 encode it.
4.  Send JSON back to Twilio:

```json
{
  "event": "media",
  "media": {
    "payload": "base64_encoded_audio..."
  }
}
```

## 4. Latency Challenges (Real-time is Hard)
In a local demo, a 3-second delay is fine. On a phone call, it's awkward.
*   **Streaming TTS**: You cannot wait for the full sentence to generate. You must stream chunks of audio as they are generated (e.g., using ElevenLabs Streaming API or OpenAI TTS Streaming).
*   **Faster Whisper**: You are already using `faster-whisper`, which is great.
*   **Interruptibility**: If the user starts talking while the AI is speaking, you must detect it and "kill" the TTS stream immediately.

## 5. Mock Code Example (FastAPI + WebSocket)

```python
from fastapi import WebSocket

@app.websocket("/call/stream")
async def call_stream(websocket: WebSocket):
    await websocket.accept()
    
    while True:
        # Receive audio chunk from Phone
        data = await websocket.receive_json()
        audio_chunk = decode_twilio_payload(data)
        
        # ... logic: buffering, VAD, Transcribe ...
        
        if user_stopped_speaking:
            text = whisper.transcribe(buffer)
            reply = llm.generate(text)
            
            # Send audio back to Phone
            audio_out = tts.generate(reply)
            await websocket.send_json({"media": {"payload": audio_out}})
```
