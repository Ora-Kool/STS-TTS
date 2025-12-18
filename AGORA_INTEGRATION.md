# Agora Triage Integration Plan

Since you are already using **Agora** for doctor-patient calls, you do **not** need Twilio. You can perform the triage purely within the Agora ecosystem.

The core concept is: **The AI acts as a "Virtual Doctor" (Bot) that joins the Agora channel first.**

## 1. The Workflow

**Current Flow:**
1. Patient presses "Call".
2. Push Notification to Doctor.
3. Doctor accepts -> Joins Channel.

**New Triage Flow:**
1. Patient presses "Call".
2. **App Trigger**: App creates the Agora Channel (e.g., `channel-123`) and joins it immediately.
3. **Notify Backend**: App hits your API endpoint `POST /start_triage { channel: "channel-123" }`.
4. **AI Joins**: Your Python Infrastructure (the "Bot") joins `channel-123` via the Agora Linux SDK.
5. **Interview**:
   - The AI listens to the patient's audio stream (via Agora).
   - The AI speaks back to the patient (injecting audio into Agora).
6. **Handover**:
   - Once AI detects triage is complete (e.g., "I have enough info"), it generates a summary.
   - AI sends summary to Doctor (Push Notification/Dashboard).
   - AI leaves the channel.
   - Doctor sees the summary, accepts the call, and joins `channel-123`.

## 2. Technical Implementation

The "Infrastructure we created" (FastAPI + Whisper + LLM) changes in one key way: **Input/Output Source**.

Instead of `Microphone` -> `AI` -> `Speaker`, we do:
`Agora Input Stream` -> `AI` -> `Agora Output Stream`.

### Required Tool: **Agora Python SDK (Beta) or Agora C++ Linux SDK (Wrapper)**
To make your server join a channel, you need the Agora SDK running on your server.

**Architecture:**
You will create a `CallManager` service. When a request comes in, it spawns a "Bot Instance" for that specific channel.

### Mock Code Logic (Adapting `main.py`)

You need to replace `audio_recorder.py` and simple playback with an **Agora Service Class**.

```python
# pseudo_code_agora_bot.py
from agora_python_sdk import AgoraRtcEngine

class AgoraTriageBot:
    def __init__(self, channel_id, user_uid):
        self.rtc = AgoraRtcEngine.create_context()
        self.rtc.join_channel(token, channel_id, "", user_uid)
        
        # Buffers for audio
        self.incoming_audio_buffer = []
        
    def on_audio_frame_received(self, uid, data):
        """
        Callback from Agora when patient speaks.
        This replaces 'record_until_silence()'
        """
        # 1. Add data to buffer
        self.incoming_audio_buffer.append(data)
        
        # 2. Run VAD (Voice Activity Detection)
        if self.detect_silence(data):
            # If user stopped speaking, trigger the pipeline
            audio_file = self.save_buffer_to_file()
            self.process_dialogue(audio_file)
            self.incoming_audio_buffer = []

    def process_dialogue(self, audio_file):
        """
        Reuse our existing logic
        """
        # 1. Transcribe
        text = whisper_service.transcribe(audio_file)
        
        # 2. Generate Reply
        reply = ai_service.generate_reply(text)
        
        # 3. TTS
        tts_file = ai_service.text_to_speech(reply)
        
        # 4. Speak back via Agora
        self.push_audio_to_channel(tts_file)

    def push_audio_to_channel(self, file_path):
        """
        Replaces 'play_audio()'
        Injects the MP3/WAV data into the Agora outgoing stream.
        """
        pcm_data = convert_mp3_to_pcm(file_path)
        self.rtc.push_audio_frame(pcm_data)
```

## 3. How to Execute This

1.  **Server Setup**: Deploy your FastAPI app on a Linux server (e.g., EC2, DigitalOcean).
2.  **SDK**: Install the **Agora Server Gateway SDK** or simply compile the **Agora Linux C++ SDK** with a Python wrapper (using `ctypes` or `pybind11`).
    *   *Note: Official Agora support for pure Python on backend is limited compared to C++, so many teams wrap the C++ "Observer" example.*
3.  **API Endpoint**:
    Add this to your `main.py`:
    
    ```python
    @app.post("/start_triage")
    def start_triage(channel_name: str):
        # Spin up a background process/thread that runs the AgoraTriageBot
        bot_process = subprocess.Popen(["python", "agora_bot_script.py", channel_name])
        return {"status": "AI joining channel"}
    ```

## 4. Summary for Your Existing Code
Your current code (`whisper_service.py`, `ai_service.py`) is **100% reusable**.
You only need to write a new "Input/Output Layer" called `agora_connector.py` that waits for Agora events instead of waiting for Microphone events.
