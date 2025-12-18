import sys
import os
import time
import requests
import queue
import threading
import uuid
from typing import Optional

# ---- MOCK SDK for Mac (Since Agora Python Server SDK is Linux-primary) ----
# In a real Ubuntu environment, you would: `pip install agora_python_sdk`
# and import agora_rtc_engine.
try:
    from agora.rtc.rtc_engine import AgoraRtcEngine, IRtcEngineEventHandler
except ImportError:
    print("Agora SDK not found (normal on Mac/Windows without custom build). Using Mock classes.")
    
    class IRtcEngineEventHandler:
        def onJoinChannelSuccess(self, channel, uid, elapsed): pass
        def onUserJoined(self, uid, elapsed): pass
        def onUserOffline(self, uid, reason): pass
        def onPcmAudioFrame(self, frame): pass # Custom mock event

    class AgoraRtcEngine:
        @staticmethod
        def create_context(): return AgoraRtcEngine()
        def initialize(self, app_id, context, event_handler): pass
        def join_channel(self, token, channel, info, uid): 
            print(f"[AgoraMock] Joining channel: {channel}")
            return 0
        def leave_channel(self): 
            print("[AgoraMock] Leaving channel")
            return 0
        def push_audio_frame(self, data):
            # This is where we would send audio back to the channel
            pass
        def register_audio_frame_observer(self, observer): pass

# -------------------------------------------------------------------------

# Configuration
# Point this to your main MVP API port
CORE_API_URL = "http://127.0.0.1:8000"
APP_ID = "YOUR_AGORA_APP_ID"  # Replace with real ID
SILENCE_THRESHOLD_RMS = 0.05
SILENCE_DURATION = 1.5

class TriageBotHandler(IRtcEngineEventHandler):
    """
    Handles events from the Agora Engine (User Joined, Audio received, etc.)
    """
    def __init__(self, engine, channel_name):
        self.engine = engine
        self.channel_name = channel_name
        self.incoming_audio_queue = queue.Queue()
        self.user_speaking = False
        self.last_speech_time = time.time()
        self.audio_buffer = [] # List of bytes/chunks
        self.processing_thread = threading.Thread(target=self.process_loop, daemon=True)
        self.processing_thread.start()

    def onJoinChannelSuccess(self, channel, uid, elapsed):
        print(f"Bot joined {channel} successfully as UID {uid}")

    def onUserJoined(self, uid, elapsed):
        print(f"User {uid} joined the channel. Waiting for audio...")

    def onPcmAudioFrame(self, frame):
        """
        Real SDK would trigger this for every 10ms/20ms of audio from a remote user.
        frame is usually an object with .buffer (bytes) property.
        """
        # 1. Simple VAD (Voice Activity Detection) on the PCM frame
        # (Conceptual check, skipping actual parsing of raw PCM bytes for MVP brevity)
        is_speech = True # Assume noise for now, in reality: calculate RMS of frame.buffer
        
        if is_speech:
            if not self.user_speaking:
                print("[VAD] User started speaking...")
                self.user_speaking = True
                self.audio_buffer = []  # Start fresh
            
            self.last_speech_time = time.time()
            self.audio_buffer.append(frame) # Accumulate
            
        else:
            # Silence
            if self.user_speaking:
                time_since_speech = time.time() - self.last_speech_time
                if time_since_speech > SILENCE_DURATION:
                    print("[VAD] Silence detected. processing phrase...")
                    self.user_speaking = False
                    
                    # Package buffer and put in queue for API processing
                    full_audio = b"".join(self.audio_buffer)
                    self.incoming_audio_queue.put(full_audio)
                    self.audio_buffer = []

    def process_loop(self):
        """
        Thread that watches for completed phrases and sends them to the core Whisper API.
        """
        while True:
            audio_bytes = self.incoming_audio_queue.get()
            if audio_bytes is None: break
            
            print(f"Processing {len(audio_bytes)} bytes of audio via Core API...")
            
            # 1. Save bytes to temp WAV file
            temp_file = f"temp_{uuid.uuid4()}.wav"
            # In reality: write PCM to WAV headers using wave module
            # For this mock, we just create a dummy file to fail gracefully or simulate
            with open(temp_file, "wb") as f:
                f.write(audio_bytes) 
            
            # 2. Call Core API (/converse endpoint which does Whisper -> AI -> TTS)
            # We use the 'converse' endpoint because it returns the AUDIO REPLY directly.
            try:
                with open(temp_file, "rb") as f:
                    response = requests.post(
                        f"{CORE_API_URL}/converse",
                        files={"file": f}
                    )
                
                if response.status_code == 200:
                    reply_audio = response.content
                    print(f"Received {len(reply_audio)} bytes of reply audio from AI.")
                    
                    # 3. Play back into Agora
                    # We would decode MP3 to PCM (using ffmpeg) and feed to buffer
                    # self.engine.push_audio_frame(decoded_pcm)
                    print("Pushing audio reply back to Agora Channel...")
                    
                else:
                    print(f"API Error: {response.text}")
                    
            except Exception as e:
                print(f"Connection Error: {e}")
            
            finally:
                if os.path.exists(temp_file):
                    os.remove(temp_file)


class AgoraService:
    def __init__(self, app_id=APP_ID):
        self.app_id = app_id
        self.engine = AgoraRtcEngine.create_context()
        self.active_bots = {} # channel_name -> handler

    def start_bot(self, channel_name, uid=0):
        """
        Spawns a bot into the specified channel.
        """
        print(f"Starting Triage Bot in channel: {channel_name}")
        
        handler = TriageBotHandler(self.engine, channel_name)
        
        # In real SDK you register the handler before joining
        # self.engine.initialize(self.app_id, None, handler)
        
        # Join
        # self.engine.join_channel(token=None, channel_name, "", uid)
        
        self.active_bots[channel_name] = handler
        return True

    def stop_bot(self, channel_name):
        if channel_name in self.active_bots:
            # self.engine.leave_channel()
            print(f"Bot leaving channel {channel_name}")
            del self.active_bots[channel_name]

# Global Instance
agora_service = AgoraService()
