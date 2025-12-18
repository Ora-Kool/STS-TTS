import requests
from gtts import gTTS
import subprocess
import platform
import os

# Configuration for Ollama
OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "meditron:7b" 

def generate_reply(text_input: str) -> str:
    """
    Generates a reply using the local Ollama API.
    """
    print(f"Generating reply for: '{text_input}' via Ollama ({OLLAMA_MODEL})")
    
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful and concise Waspito AI voice assistant. Keep your answers short and conversation-friendly."
            },
            {
                "role": "user",
                "content": text_input
            }
        ],
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status()
        
        data = response.json()
        reply = data.get("message", {}).get("content", "")
        
        if not reply:
            return "I heard you, but I don't know what to say."

        return reply.strip()
            
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to Ollama. Is it running?")
        return "I cannot connect to my brain. Please make sure Ollama is running."
    except Exception as e:
        print(f"Ollama API failed: {e}")
        return "I am having trouble thinking right now."

def play_audio(file_path: str):
    """
    Plays an audio file depending on the OS.
    """
    system = platform.system()
    try:
        if system == "Darwin":  # macOS
            subprocess.run(["afplay", file_path], check=True)
        elif system == "Linux":
            subprocess.run(["aplay", file_path], check=True) # or paplay
        elif system == "Windows":
            os.startfile(file_path)
    except Exception as e:
        print(f"Error playing audio: {e}")

def text_to_speech(text: str, output_filename: str) -> str:
    """
    Converts text to speech, saves it, AND plays it.
    """
    print(f"Converting text to speech: '{text}'")
    
    clean_text = text.replace("*", "").replace("#", "").replace("\n", " ")
    tts = gTTS(text=clean_text, lang='en', slow=False)
    
    output_path = f"response_{output_filename}.mp3"
    tts.save(output_path)
    
    # Play the audio immediately
    print(f"Playing audio: {output_path}")
    play_audio(output_path)
    
    return output_path
