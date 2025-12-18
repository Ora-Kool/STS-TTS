import os
import subprocess
from faster_whisper import WhisperModel

# Initialize the model. 
# We use "base" model for a good balance of speed and accuracy for an MVP.
# device="cpu" is used to ensure compatibility. 
# compute_type="int8" is efficient for CPU.
model_size = "base"
print(f"Loading Fast-Whisper model: {model_size}...")
model = WhisperModel(model_size, device="cpu", compute_type="int8")
print("Model loaded.")

def preprocess_audio(input_path: str) -> str:
    """
    Converts audio to 16kHz mono wav using ffmpeg.
    Returns the path to the converted file.
    """
    output_path = f"{input_path}_processed.wav"
    
    # ffmpeg command: 
    # -y (overwrite)
    # -i input
    # -ar 16000 (sample rate)
    # -ac 1 (mono)
    # -c:a pcm_s16le (wav format)
    command = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-ar", "16000",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        output_path
    ]
    
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"FFmpeg failed to convert audio: {e}")
        
    return output_path

def transcribe_audio(file_path: str) -> str:
    """
    Transcribes the audio file using Fast-Whisper.
    1. Preprocesses the audio.
    2. Runs transcription.
    3. Cleans up temp files.
    """
    converted_path = None
    try:
        # Step 1: Preprocess (Convert to 16k mono)
        converted_path = preprocess_audio(file_path)
        
        # Step 2: Transcribe
        # segments is a generator
        # We allow auto-detection but verify the result against accepted languages.
        segments, info = model.transcribe(converted_path, beam_size=5)
        
        detected_lang = info.language
        confidence = info.language_probability
        
        print(f"Detected language: {detected_lang} ({confidence:.2f})")
        
        ACCEPTED_LANGUAGES = {"en", "fr"}
        
        if detected_lang not in ACCEPTED_LANGUAGES:
            # If the model is very confident it's another language (e.g. user specifically spoke Spanish),
            # we might want to allow it found wanted? 
            # But the user asked to "make sure it doesn't auto change".
            # Often, silence/noise detects as 'pt' or 'cy' etc.
            print(f"Filtering out detected language '{detected_lang}' (not in {ACCEPTED_LANGUAGES}). treating as silence/noise.")
            return ""

        # Collect text from all segments
        full_text = " ".join([segment.text for segment in segments])
        
        return full_text.strip()
    
    except Exception as e:
        print(f"Error during transcription: {e}")
        raise e
    finally:
        # Step 3: Cleanup converted file
        if converted_path and os.path.exists(converted_path):
            os.remove(converted_path)
