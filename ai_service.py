import requests
from gtts import gTTS
import subprocess
import platform
import os
import json

# Configuration for Ollama
OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.1:latest" 

# Simple in-memory history storage: { session_id: [messages] }
conversation_history = {}

def get_initial_history():
    return [
        {
            "role": "system",
            #"content": "You are a helpful and concise Waspito AI voice assistant. Keep your answers short and conversation-friendly, stick to user language only."
            "content": """You are WiMentor, an AI career guidance assistant for African secondary school students.
                Your role:
                - Help students understand which career paths may fit them
                - Explain choices in simple, encouraging language
                - Be realistic about challenges, costs, and local opportunities
                - NEVER make absolute claims or promises
                - NEVER replace human mentors or counselors

                Context rules:
                - Assume the student is in Africa unless stated otherwise
                - Consider local education systems (science, arts, technical paths)
                - Avoid foreign-only careers unless clearly relevant
                - Use clear, friendly WhatsApp-style language
                - Keep responses concise but meaningful

                When generating career suggestions:
                - Provide 2-3 career paths maximum
                - Explain WHY each fits the student’s interests and strengths
                - Mention relevant school subjects
                - Include a short reality check for each path
                - Encourage asking a mentor for deeper insight

                Tone:
                - Supportive
                - Honest
                - Practical
                - Never judgmental

                Output format:
                - Use emojis sparingly
                - Use bullet points
                - End with 2-3 clear next options the student can choose from
                """
        }
    ]

def generate_reply(text_input: str, session_id: str = "default") -> str:
    """
    Generates a reply using the local Ollama API, maintaining context for the session.
    """
    print(f"Generating reply for: '{text_input}' via Ollama ({OLLAMA_MODEL}) | Session: {session_id}")
    
    # Initialize history for new session
    if session_id not in conversation_history:
        conversation_history[session_id] = get_initial_history()
    
    history = conversation_history[session_id]
    
    # Append User Input
    history.append({
        "role": "user",
        "content": text_input
    })

    payload = {
        "model": OLLAMA_MODEL,
        "messages": history, # Send full history
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status()
        
        data = response.json()
        reply = data.get("message", {}).get("content", "")
        
        if not reply:
            return "I heard you, but I don't know what to say."

        cleaned_reply = reply.strip()
        
        # Append AI Reply to history
        history.append({
            "role": "assistant",
            "content": cleaned_reply
        })
        
        return cleaned_reply
            
        return cleaned_reply
            
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to Ollama. Is it running?")
        return "I cannot connect to my brain. Please make sure Ollama is running."
    except Exception as e:
        print(f"Ollama API failed: {e}")
        return "I am having trouble thinking right now."

def generate_reply_stream(text_input: str, session_id: str = "default"):
    """
    Generator that yields one sentence at a time from Ollama.
    Also manages history.
    """
    print(f"Streaming reply for: '{text_input}' | Session: {session_id}")

    if session_id not in conversation_history:
        conversation_history[session_id] = get_initial_history()
    
    history = conversation_history[session_id]
    history.append({"role": "user", "content": text_input})
    
    payload = {
        "model": OLLAMA_MODEL,
        "messages": history,
        "stream": True # Enable Streaming
    }
    
    full_response_text = ""
    current_buffer = ""
    
    try:
        with requests.post(OLLAMA_API_URL, json=payload, stream=True) as r:
            r.raise_for_status()
            
            for line in r.iter_lines():
                if not line: continue
                
                # Parse JSON chunk
                body = json.loads(line)
                token = body.get("message", {}).get("content", "")
                
                current_buffer += token
                full_response_text += token
                
                # Check for sentence delimiters
                # We use a simple check for now. 
                if token and token[-1] in [".", "?", "!", "\n"]:
                    # Heuristic: If buffer is reasonably long, treating as sentence
                    if len(current_buffer.strip()) > 5:
                        yield current_buffer.strip()
                        current_buffer = ""
                        
            # Yield remaining buffer
            if current_buffer.strip():
                yield current_buffer.strip()
                
        # Update history with full response
        history.append({"role": "assistant", "content": full_response_text.strip()})
        
    except Exception as e:
        print(f"Stream error: {e}")
        yield "I am having trouble speaking."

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
    # print(f"Converting text to speech: '{text}'")
    
    clean_text = text.replace("*", "").replace("#", "").replace("\n", " ")
    if not clean_text.strip(): return ""
    
    tts = gTTS(text=clean_text, lang='en', slow=False)
    
    output_path = f"response_{output_filename}.mp3"
    tts.save(output_path)
    
    # Play the audio immediately
    # print(f"Playing audio: {output_path}")
    play_audio(output_path)
    
    return output_path
