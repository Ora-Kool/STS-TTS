from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
import shutil
import os
import uuid
import time
from whisper_service import transcribe_audio
from ai_service import generate_reply, text_to_speech
from audio_recorder import record_until_silence, record_fixed

app = FastAPI(title="Fast-Whisper Transcription & Chat API")

TEMP_DIR = "temp_uploads"
os.makedirs(TEMP_DIR, exist_ok=True)

# ... (Previous endpoints /transcribe, /converse kept for compatibility) ...

@app.post("/transcribe")
async def transcribe_endpoint(file: UploadFile = File(...)):
    filename = f"{uuid.uuid4()}_upload.tmp"
    path = os.path.join(TEMP_DIR, filename)
    try:
        with open(path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return {"text": transcribe_audio(path)}
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        if os.path.exists(path): os.remove(path)

@app.post("/converse")
async def converse_endpoint(file: UploadFile = File(...)):
    filename = f"{uuid.uuid4()}_conv.tmp"
    path = os.path.join(TEMP_DIR, filename)
    try:
        with open(path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Logic duplicated for simplicity in this file, or we could refactor
        text = transcribe_audio(path)
        reply = generate_reply(text or "Only silence")
        audio_out = text_to_speech(reply, "reply")
        
        return FileResponse(audio_out, media_type="audio/mpeg", filename="reply.mp3")
        
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        if os.path.exists(path): os.remove(path)

@app.post("/call")
async def call_endpoint():
    """
    Starts a CONVERSATIONAL LOOP on the server.
    This will block the request until the call is finished (user hangs up or timeout).
    Using a generator to verify it's running via logs/stream.
    """
    return StreamingResponse(conversation_loop(), media_type="text/plain")

def conversation_loop():
    """
    The main logic for the 'Phone Call'.
    Yields log messages to the HTTP client.
    """
    yield "Call started. Speak now...\n"
    
    # Generate a unique session ID for this call
    session_id = str(uuid.uuid4())
    yield f"Session ID: {session_id}\n"
    
    silence_strikes = 0
    MAX_STRIKES = 2
    
    while True:
        # 1. Listen (VAD)
        # This blocks until user stops speaking
        audio_file = None
        try:
            audio_file = record_until_silence()
        except Exception as e:
            yield f"Error recording: {e}\n"
            break
            
        if audio_file is None:
            # Timeout / No speech matched
            yield "Silence detected...\n"
            silence_strikes += 1
            
            if silence_strikes >= MAX_STRIKES:
                yield "Too much silence. Hanging up.\n"
                
                # Speak the hangup message
                hangup_file = text_to_speech("I am hanging up right now.", "hangup")
                # Wait for it? text_to_speech blocks on playback based on our previous step
                
                if os.path.exists(hangup_file): os.remove(hangup_file)
                break
            
            continue
        
        # Reset strikes if we heard something
        silence_strikes = 0
        
        try:
            # 2. Transcribe
            user_text = transcribe_audio(audio_file)
            yield f"User said: {user_text}\n"
            
            if not user_text.strip():
                # Whisper sometimes returns empty string even if VAD triggered
                yield "heard noise but no text.\n"
                continue

            # 3. Generate Reply (Streaming)
            yield "AI generating reply...\n"
            
            # Use streaming generator
            # This yields sentences one by one
            from ai_service import generate_reply_stream
            
            chunk_idx = 0
            for reply_chunk in generate_reply_stream(user_text, session_id):
                chunk_idx += 1
                yield f"AI (Part {chunk_idx}): {reply_chunk}\n"
                
                # 4. Speak Reply Chunk
                # This plays audio on the SERVER
                # We use a unique name for each chunk
                chunk_filename = f"{str(uuid.uuid4())}_part{chunk_idx}"
                tts_file = text_to_speech(reply_chunk, chunk_filename)
                
                # Cleanup TTS file after playing
                if tts_file and os.path.exists(tts_file): 
                    os.remove(tts_file)
            
        except Exception as e:
            yield f"Error in loop: {e}\n"
            
        except Exception as e:
            yield f"Error in loop: {e}\n"
        finally:
            if audio_file and os.path.exists(audio_file):
                os.remove(audio_file)
        
        # Loop continues immediately to listen again
        yield "Listening again...\n"

    yield "Call ended.\n"
