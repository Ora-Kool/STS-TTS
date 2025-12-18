import sounddevice as sd
from scipy.io.wavfile import write
import numpy as np
import uuid
import time
import os

# Settings
FREQ = 16000
CHANNELS = 1
# Threshold for detecting voice (user needs to adjust based on mic sensitivity)
# 0.01 is a conservative starting point for normalized audio
SILENCE_THRESHOLD = 0.02 
SILENCE_DURATION = 2.0  # Seconds of silence to mark end of speech
MAX_RECORD_SECONDS = 30 # Safety limit

def record_fixed(duration_seconds: int = 5) -> str:
    """Old fixed duration recorder"""
    recording = sd.rec(int(duration_seconds * FREQ), samplerate=FREQ, channels=CHANNELS)
    sd.wait()
    filename = f"rec_{uuid.uuid4()}.wav"
    write(filename, FREQ, recording)
    return filename

def record_until_silence() -> str:
    """
    Listens and records until the user stops speaking.
    Returns the filename of the recording.
    Returns None if no speech was detected (timeout).
    """
    print("Listening for speech...")
    
    audio_chunks = []
    
    # Simple state machine
    started_speaking = False
    silence_start_time = None
    start_time = time.time()
    
    # Stream callback or blocking loop? 
    # Blocking loop with small chunks is easier to reason about for MVP.
    chunk_duration = 0.2 # 200ms chunks
    chunk_size = int(FREQ * chunk_duration)
    
    with sd.InputStream(samplerate=FREQ, channels=CHANNELS) as stream:
        while True:
            # Read chunk
            audio_chunk, overflowed = stream.read(chunk_size)
            
            # Check volume (Root Mean Square)
            # audio_chunk is numpy array of float32 if we didn't specify dtype, 
            # assume sounddevice default is float32 [-1.0, 1.0]
            rms = np.sqrt(np.mean(audio_chunk**2))
            
            # Logic
            if rms > SILENCE_THRESHOLD:
                if not started_speaking:
                    print("Voice detected! Recording...")
                    started_speaking = True
                silence_start_time = None # Reset silence timer
            
            elif started_speaking:
                # We are in silence after speech
                if silence_start_time is None:
                    silence_start_time = time.time()
                elif time.time() - silence_start_time > SILENCE_DURATION:
                    print("Silence detected. Stopping recording.")
                    break
            
            else:
                # Haven't started speaking yet
                if time.time() - start_time > 5.0:
                     # 5 seconds of silence at start = no input
                     return None
            
            if started_speaking:
                audio_chunks.append(audio_chunk)
                
                # Safety cutoff
                if time.time() - start_time > MAX_RECORD_SECONDS:
                    break

    if not audio_chunks:
        return None
        
    # Concatenate all chunks
    recording = np.concatenate(audio_chunks, axis=0)
    
    filename = f"rec_{uuid.uuid4()}.wav"
    write(filename, FREQ, recording)
    
    return filename
