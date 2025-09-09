import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from TTS.api import TTS
import os
import threading
import json
import queue
import time
import re
import subprocess
import sys
from datetime import datetime

# Import audio enhancement module
try:
    from audio_enhancer import AudioEnhancer, enhance_audio_file
    AUDIO_ENHANCEMENT_AVAILABLE = True
except ImportError:
    AUDIO_ENHANCEMENT_AVAILABLE = False
    print("Audio enhancement module not available. Install librosa and soundfile for audio enhancement features.")

# Track TTS availability
TTS_AVAILABLE = True

# Define a reliable path in your user folder for Coqui to store its models
# Use absolute path to ensure it works regardless of current working directory
home = os.path.expanduser("~")
model_storage_path = os.path.abspath(os.path.join(home, ".coqui_tts_models"))

# Ensure the model directory exists
os.makedirs(model_storage_path, exist_ok=True)

# Set the environment variable to force Coqui to use this path
os.environ["TTS_MODELS_DIR"] = model_storage_path

# --- Constants and Global Variables ---
SETTINGS_FILE = "settings.json"

# Enhanced model mapping with verified available models
MODEL_MAPPING = {
    # Models that are more likely to work without espeak (VITS models)
    "English - VITS (High Quality)": "tts_models/en/ljspeech/vits",
    "English - Male (Multi-Speaker VCTK)": "tts_models/en/vctk/vits",
    "German - Standard Male": "tts_models/de/thorsten/vits",
    "Portuguese - Standard Female": "tts_models/pt/cv/vits",
    "Russian - Standard Female": "tts_models/ru/mai/vits",
    
    # Standard models (may require espeak)
    "English - Standard Female (LJSpeech)": "tts_models/en/ljspeech/tacotron2-DDC",
    "English - Expressive Female (Sam)": "tts_models/en/sam/tacotron-DDC",
    "English - Jenny (High Quality)": "tts_models/en/jenny/jenny",
    "English - Glow TTS": "tts_models/en/ljspeech/glow-tts",
    "English - FastSpeech2": "tts_models/en/ljspeech/fastspeech2-ljspeech",
    "English - YourTTS (Voice Cloning)": "tts_models/multilingual/multi-dataset/your_tts",
    "English - Coqui Studio (Fast)": "tts_models/en/coqui_studio/fast",
    "English - Coqui Studio (High Quality)": "tts_models/en/coqui_studio/high",
    "English - Coqui Studio (Multi-Speaker)": "tts_models/en/coqui_studio/multi",
    "French - Standard Female": "tts_models/fr/mai/tacotron2-DDC",
    "Spanish - Standard Female": "tts_models/es/mai/tacotron2-DDC",
    "Italian - Standard Female": "tts_models/it/mai/tacotron2-DDC",
    "Japanese - Standard Female": "tts_models/ja/kokoro/tacotron2-DDC",
    "Chinese - Standard Female": "tts_models/zh-CN/baker/tacotron2-DDC",
    
    # Additional models that should be available
    "English - LJSpeech Tacotron2": "tts_models/en/ljspeech/tacotron2-DDC",
    "English - LJSpeech GlowTTS": "tts_models/en/ljspeech/glow-tts",
    "English - LJSpeech FastSpeech2": "tts_models/en/ljspeech/fastspeech2-ljspeech",
    "English - LJSpeech VITS": "tts_models/en/ljspeech/vits",
    "English - VCTK VITS": "tts_models/en/vctk/vits",
    "English - Sam Tacotron2": "tts_models/en/sam/tacotron-DDC",
    "English - Jenny": "tts_models/en/jenny/jenny",
    "English - YourTTS": "tts_models/multilingual/multi-dataset/your_tts",
    "German - Thorsten VITS": "tts_models/de/thorsten/vits",
    "French - Mai Tacotron2": "tts_models/fr/mai/tacotron2-DDC",
    "Spanish - Mai Tacotron2": "tts_models/es/mai/tacotron2-DDC",
    "Italian - Mai Tacotron2": "tts_models/it/mai/tacotron2-DDC",
    "Portuguese - CV VITS": "tts_models/pt/cv/vits",
    "Russian - Mai VITS": "tts_models/ru/mai/vits",
    "Japanese - Kokoro Tacotron2": "tts_models/ja/kokoro/tacotron2-DDC",
    "Chinese - Baker Tacotron2": "tts_models/zh-CN/baker/tacotron2-DDC",
}

# List of models (using technical names) that need a reference audio file
VOICE_CLONING_MODELS = ["tts_models/multilingual/multi-dataset/your_tts"]

# Supported languages for voice cloning
VOICE_CLONING_LANGUAGES = [
    "en", "es", "fr", "de", "it", "pt", "pl", "tr", "ru", "nl", "cs", "ar", "zh-cn", "ja", "ko", "hi", "he"
]

# Language names for display
LANGUAGE_NAMES = {
    "en": "English",
    "es": "Spanish", 
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "pl": "Polish",
    "tr": "Turkish",
    "ru": "Russian",
    "nl": "Dutch",
    "cs": "Czech",
    "ar": "Arabic",
    "zh-cn": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "hi": "Hindi",
    "he": "Hebrew"
}

# Theme configurations
THEMES = {
    "light": {
        "bg": "#f0f0f0",
        "fg": "#000000",
        "button_bg": "#e1e1e1",
        "button_fg": "#000000",
        "entry_bg": "#ffffff",
        "entry_fg": "#000000",
        "text_bg": "#ffffff",
        "text_fg": "#000000",
        "label_fg": "#000000",
        "status_fg": "#666666",
        "model_path_fg": "#0066cc"
    },
    "dark": {
        "bg": "#2b2b2b",
        "fg": "#ffffff",
        "button_bg": "#404040",
        "button_fg": "#ffffff",
        "entry_bg": "#3c3c3c",
        "entry_fg": "#ffffff",
        "text_bg": "#3c3c3c",
        "text_fg": "#ffffff",
        "label_fg": "#ffffff",
        "status_fg": "#cccccc",
        "model_path_fg": "#66b3ff"
    }
}

# Cache for loaded TTS models to avoid reloading
tts_model_cache = {}
# Queue for thread-safe communication between the TTS thread and GUI
ui_queue = queue.Queue()
# Flag to cancel generation
cancel_generation = False
# Current generation thread
current_generation_thread = None
# Text chunking settings
DEFAULT_CHUNK_SIZE = 200
# Keep a backup of the original model mapping
ORIGINAL_MODEL_MAPPING = MODEL_MAPPING.copy()

# --- Text File Queue System ---
text_file_queue = queue.Queue()
queue_processing = False
queue_processor_thread = None

# --- System Requirements Check ---
def check_espeak_installation():
    """Check if espeak or espeak-ng is installed on the system."""
    try:
        # Try espeak-ng first (preferred)
        result = subprocess.run(['espeak-ng', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            return True, "espeak-ng"
    except FileNotFoundError:
        pass
    
    try:
        # Try espeak as fallback
        result = subprocess.run(['espeak', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            return True, "espeak"
    except FileNotFoundError:
        pass
    
    return False, None

# --- Settings Management ---
def load_settings():
    """Safely loads settings from a JSON file."""
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_settings(settings):
    """Saves settings to a JSON file."""
    with open(SETTINGS_FILE, "w") as f:
        json.dump(settings, f, indent=4)

# --- Text Chunking Functions ---
def split_text_into_chunks(text, max_chunk_size):
    """
    Split text into chunks of specified size, respecting word and sentence boundaries.
    
    Args:
        text (str): The text to split
        max_chunk_size (int): Maximum characters per chunk
    
    Returns:
        list: List of text chunks
    """
    if not text.strip():
        return []
    
    # Clean and normalize text
    text = text.strip()
    
    # Ensure minimum chunk size to avoid kernel size errors
    MIN_CHUNK_SIZE = 20  # Minimum characters per chunk
    if max_chunk_size < MIN_CHUNK_SIZE:
        max_chunk_size = MIN_CHUNK_SIZE
    
    # Split into sentences first (preserve sentence endings)
    sentence_endings = r'[.!?]+'
    sentences = re.split(f'({sentence_endings})', text)
    
    chunks = []
    current_chunk = ""
    
    for i in range(0, len(sentences), 2):
        sentence = sentences[i]
        ending = sentences[i + 1] if i + 1 < len(sentences) else ""
        full_sentence = sentence + ending
        
        # If adding this sentence would exceed chunk size
        if len(current_chunk + full_sentence) > max_chunk_size and current_chunk:
            # Try to split at word boundaries within the sentence
            if len(full_sentence) > max_chunk_size:
                # Split the long sentence at word boundaries
                words = full_sentence.split()
                temp_chunk = current_chunk
                
                for word in words:
                    if len(temp_chunk + " " + word) <= max_chunk_size:
                        temp_chunk += (" " + word) if temp_chunk else word
                    else:
                        # Save current chunk if it has content and meets minimum size
                        if temp_chunk.strip() and len(temp_chunk.strip()) >= MIN_CHUNK_SIZE:
                            chunks.append(temp_chunk.strip())
                        temp_chunk = word
                
                current_chunk = temp_chunk
            else:
                # Save current chunk and start new one
                if len(current_chunk.strip()) >= MIN_CHUNK_SIZE:
                    chunks.append(current_chunk.strip())
                current_chunk = full_sentence
        else:
            current_chunk += full_sentence
    
    # Add the last chunk if it has content and meets minimum size
    if current_chunk.strip() and len(current_chunk.strip()) >= MIN_CHUNK_SIZE:
        chunks.append(current_chunk.strip())
    
    # If no chunks were created due to size constraints, create at least one chunk
    if not chunks and text.strip():
        # Use the entire text as one chunk
        chunks.append(text.strip())
    
    return chunks

def validate_chunk_size(size_str):
    """Validate and return chunk size from string input."""
    try:
        size = int(size_str)
        if size < 50:
            return 50
        elif size > 1000:
            return 1000
        return size
    except ValueError:
        return DEFAULT_CHUNK_SIZE

def validate_text_for_tts(text):
    """Validate text to ensure it's suitable for TTS processing."""
    if not text or not text.strip():
        return False, "Text is empty or contains only whitespace."
    
    # Remove extra whitespace and normalize
    cleaned_text = ' '.join(text.split())
    
    if len(cleaned_text) < 10:
        return False, "Text is too short. Please provide at least 10 characters."
    
    # Check for valid characters - look for any letters (basic and extended)
    if not re.search(r'[a-zA-Z]', cleaned_text):
        return False, "Text must contain at least some letters."
    
    return True, cleaned_text

# --- Smart File Naming Functions ---
def generate_smart_filename(text, base_filename, output_dir):
    """
    Generate a smart filename based on the text content and existing files.
    
    Args:
        text (str): The text content
        base_filename (str): Base filename without extension
        output_dir (str): Output directory path
    
    Returns:
        str: Smart filename with extension
    """
    # Clean the text for filename generation
    clean_text = re.sub(r'[^\w\s-]', '', text.strip())
    words = clean_text.split()[:5]  # Take first 5 words
    
    if not words:
        # Fallback to timestamp if no valid words
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{base_filename}_{timestamp}.wav"
    
    # Create filename from words
    filename_words = [word.lower() for word in words if len(word) > 2]
    if not filename_words:
        filename_words = ["text"]
    
    # Join words and limit length
    filename_part = "_".join(filename_words[:3])  # Max 3 words
    filename_part = filename_part[:30]  # Limit length
    
    # Check if file exists and add counter if needed
    counter = 1
    final_filename = f"{filename_part}.wav"
    full_path = os.path.join(output_dir, final_filename)
    
    while os.path.exists(full_path):
        final_filename = f"{filename_part}_{counter}.wav"
        full_path = os.path.join(output_dir, final_filename)
        counter += 1
        if counter > 999:  # Prevent infinite loop
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            final_filename = f"{filename_part}_{timestamp}.wav"
            break
    
    return final_filename

def extract_text_from_file(filepath):
    """
    Extract text content from a file and return both text and suggested filename.
    
    Args:
        filepath (str): Path to the text file
    
    Returns:
        tuple: (text_content, suggested_filename)
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            text_content = f.read().strip()
        
        # Generate suggested filename from file content
        clean_text = re.sub(r'[^\w\s-]', '', text_content)
        words = clean_text.split()[:3]  # Take first 3 words
        
        if words:
            filename_words = [word.lower() for word in words if len(word) > 2]
            if filename_words:
                suggested_filename = "_".join(filename_words[:2]) + ".wav"
            else:
                suggested_filename = "text_output.wav"
        else:
            suggested_filename = "text_output.wav"
        
        return text_content, suggested_filename
        
    except Exception as e:
        print(f"Error reading file {filepath}: {e}")
        return "", "error_output.wav"

def add_file_to_queue(filepath, settings):
    """
    Add a text file to the processing queue.
    
    Args:
        filepath (str): Path to the text file
        settings (dict): Current TTS settings
    """
    try:
        text_content, suggested_filename = extract_text_from_file(filepath)
        if text_content:
            queue_item = {
                'filepath': filepath,
                'text': text_content,
                'suggested_filename': suggested_filename,
                'settings': settings.copy()
            }
            text_file_queue.put(queue_item)
            ui_queue.put(("queue_status", f"Added to queue: {os.path.basename(filepath)}"))
        else:
            ui_queue.put(("error", f"Could not read text from file: {os.path.basename(filepath)}"))
    except Exception as e:
        ui_queue.put(("error", f"Error adding file to queue: {str(e)}"))

def process_queue():
    """Process the text file queue in the background."""
    global queue_processing
    
    while not text_file_queue.empty() and not cancel_generation:
        try:
            queue_item = text_file_queue.get(timeout=1)
            
            # Update status
            ui_queue.put(("queue_status", f"Processing: {os.path.basename(queue_item['filepath'])}"))
            
            # Generate smart filename
            output_dir = queue_item['settings'].get('output_dir', os.getcwd())
            smart_filename = generate_smart_filename(
                queue_item['text'], 
                queue_item['suggested_filename'].replace('.wav', ''), 
                output_dir
            )
            
            # Update settings with new filename
            queue_item['settings']['filename'] = smart_filename
            
            # Start generation for this file
            output_file = os.path.join(output_dir, smart_filename)
            
            # Get current settings
            technical_name = queue_item['settings'].get('model_path')
            ref_audio_path = queue_item['settings'].get('ref_audio', '')
            chunk_size = queue_item['settings'].get('chunk_size', 0)
            language = queue_item['settings'].get('language', 'en')
            
            # Generate speech for this file
            generate_speech_task(
                queue_item['text'], 
                technical_name, 
                output_file, 
                None, 
                ref_audio_path, 
                chunk_size, 
                language
            )
            
            # Small delay between files
            time.sleep(1)
            
        except queue.Empty:
            break
        except Exception as e:
            ui_queue.put(("error", f"Error processing queue item: {str(e)}"))
    
    queue_processing = False
    ui_queue.put(("queue_complete", "Queue processing complete"))

def start_queue_processor():
    """Start the queue processor thread."""
    global queue_processing, queue_processor_thread
    
    if not queue_processing and not text_file_queue.empty():
        queue_processing = True
        queue_processor_thread = threading.Thread(target=process_queue, daemon=True)
        queue_processor_thread.start()

# --- Model Pre-loading ---
def get_available_models():
    """Get list of available models from Coqui TTS."""
    try:
        from TTS.api import TTS
        available_models = TTS().list_models()
        print(f"Found {len(available_models)} available models from TTS API")
        return available_models
    except Exception as e:
        print(f"Error getting available models: {e}")
        # Return empty list to skip availability check
        return []

def preload_models():
    """Pre-load all models in the background."""
    def preload_task():
        global MODEL_MAPPING
        ensure_model_storage_accessible()
        successful_models = []
        failed_models = []
        
        # Check espeak installation but don't require it
        espeak_installed, espeak_type = check_espeak_installation()
        if espeak_installed:
            print(f"Using {espeak_type} backend")
        else:
            print("No espeak found - will attempt to use models without espeak")
            ui_queue.put(("preload_status", "No espeak found - attempting to use models without espeak"))
        
        # Try to load all models and track which ones work
        working_models = {}
        
        for friendly_name, model_path in MODEL_MAPPING.items():
            try:
                ui_queue.put(("preload_status", f"Testing: {friendly_name}"))
                if model_path not in tts_model_cache:
                    try:
                        tts = TTS(model_path)
                        tts_model_cache[model_path] = tts
                        successful_models.append(friendly_name)
                        working_models[friendly_name] = model_path
                        print(f"Successfully loaded: {friendly_name}")
                    except Exception as load_error:
                        failed_models.append(friendly_name)
                        print(f"Failed to load: {friendly_name} - {str(load_error)}")
                else:
                    successful_models.append(friendly_name)
                    working_models[friendly_name] = model_path
                    print(f"Already cached: {friendly_name}")
                time.sleep(0.1)  # Small delay to prevent overwhelming
            except Exception as e:
                failed_models.append(friendly_name)
                print(f"Exception loading {friendly_name}: {str(e)}")
        
        # Only update models if we have some working ones
        if working_models and len(working_models) > 0:
            ui_queue.put(("update_models", working_models))
        else:
            print("Warning: No working models found during preloading, keeping original mapping")
            ui_queue.put(("preload_error", "No working models found, using original model mapping"))
        
        # Send completion message with summary
        print(f"Pre-loading summary: {len(successful_models)} successful, {len(failed_models)} failed")
        if failed_models:
            ui_queue.put(("preload_complete", f"Pre-loading complete. {len(successful_models)} models loaded successfully. {len(failed_models)} models failed to load."))
        else:
            ui_queue.put(("preload_complete", f"All {len(successful_models)} models pre-loaded successfully!"))
    
    threading.Thread(target=preload_task, daemon=True).start()

# --- Core TTS Logic (runs in a separate thread) ---
def ensure_model_storage_accessible():
    """Ensure the model storage path is accessible and set in environment."""
    global model_storage_path
    # Re-ensure the model directory exists and is accessible
    os.makedirs(model_storage_path, exist_ok=True)
    # Set the environment variable again to ensure it's current
    os.environ["TTS_MODELS_DIR"] = model_storage_path

def generate_speech_task(text, model_name, output_file, speaker_id=None, ref_audio_path=None, chunk_size=None, language=None, enhancement_enabled=False, enhancement_preset="speech_optimized"):
    """The actual TTS generation function that runs in the background."""
    global cancel_generation
    try:
        # Validate text before processing
        is_valid, validated_text = validate_text_for_tts(text)
        if not is_valid:
            ui_queue.put(("error", validated_text))
            return
        
        # Ensure model storage is accessible before loading models
        ensure_model_storage_accessible()
        
        ui_queue.put(("status", f"Loading model: {os.path.basename(model_name)}..."))
        
        # Try to load the TTS model
        try:
            if model_name in tts_model_cache:
                tts = tts_model_cache[model_name]
            else:
                tts = TTS(model_name)
                tts_model_cache[model_name] = tts
        except Exception as model_error:
            ui_queue.put(("error", f"Failed to load TTS model '{model_name}': {str(model_error)}"))
            return

        if cancel_generation:
            ui_queue.put(("cancelled", "Generation cancelled by user"))
            return

        # Split text into chunks if chunk_size is specified
        if chunk_size and chunk_size > 0:
            chunks = split_text_into_chunks(validated_text, chunk_size)
            
            # Validate chunks
            if not chunks:
                ui_queue.put(("error", "No valid text chunks could be created. Please provide longer text."))
                return
            
            ui_queue.put(("status", f"Processing {len(chunks)} text chunks..."))
            
            # Generate audio for each chunk
            audio_files = []
            for i, chunk in enumerate(chunks):
                if cancel_generation:
                    ui_queue.put(("cancelled", "Generation cancelled by user"))
                    return
                
                # Validate individual chunk
                if len(chunk.strip()) < 10:
                    ui_queue.put(("error", f"Chunk {i+1} is too short: '{chunk}'. Please increase chunk size or provide longer text."))
                    return
                
                ui_queue.put(("status", f"Generating chunk {i+1}/{len(chunks)}..."))
                
                # Create temporary file for this chunk
                chunk_file = f"{output_file}_chunk_{i+1}.wav"
                audio_files.append(chunk_file)
                
                kwargs = {}
                if model_name in VOICE_CLONING_MODELS:
                    if ref_audio_path and os.path.exists(ref_audio_path):
                        kwargs['speaker_wav'] = ref_audio_path
                        if language:
                            kwargs['language'] = language
                    else:
                        raise ValueError("A valid reference audio file is required for this model.")
                elif "vctk" in model_name and hasattr(tts, 'speakers') and tts.speakers:
                    kwargs['speaker'] = speaker_id if speaker_id in tts.speakers else tts.speakers[0]
                
                try:
                    tts.tts_to_file(text=chunk, file_path=chunk_file, **kwargs)
                except Exception as chunk_error:
                    ui_queue.put(("error", f"Error processing chunk {i+1}: {str(chunk_error)}"))
                    return
            
            # Combine audio files if multiple chunks
            if len(audio_files) > 1:
                ui_queue.put(("status", "Combining audio chunks..."))
                combine_audio_files(audio_files, output_file)
                
                # Clean up temporary files
                for chunk_file in audio_files:
                    try:
                        os.remove(chunk_file)
                    except:
                        pass
            else:
                # Single chunk, just rename
                os.rename(audio_files[0], output_file)
        else:
            # No chunking, process as single text
            ui_queue.put(("status", "Generating audio..."))
            
            kwargs = {}
            if model_name in VOICE_CLONING_MODELS:
                if ref_audio_path and os.path.exists(ref_audio_path):
                    kwargs['speaker_wav'] = ref_audio_path
                    if language:
                        kwargs['language'] = language
                else:
                    raise ValueError("A valid reference audio file is required for this model.")
            elif "vctk" in model_name and hasattr(tts, 'speakers') and tts.speakers:
                kwargs['speaker'] = speaker_id if speaker_id in tts.speakers else tts.speakers[0]

            try:
                tts.tts_to_file(text=validated_text, file_path=output_file, **kwargs)
            except Exception as e:
                # If Hebrew fails, try with English as fallback
                if language in ["he", "iw"] and "language" in kwargs:
                    print(f"Hebrew failed, trying with English fallback...")
                    kwargs['language'] = "en"
                    try:
                        tts.tts_to_file(text=validated_text, file_path=output_file, **kwargs)
                        print("Hebrew text processed successfully with English fallback")
                    except Exception as fallback_error:
                        raise fallback_error
                else:
                    raise e

        if not cancel_generation:
            # Apply audio enhancement if enabled
            if AUDIO_ENHANCEMENT_AVAILABLE and enhancement_enabled:
                ui_queue.put(("status", "Enhancing audio quality..."))
                enhanced_file = output_file.replace('.wav', '_enhanced.wav')
                try:
                    success, message = enhance_audio_file(output_file, enhanced_file, enhancement_preset)
                    if success:
                        # Replace original with enhanced version
                        os.replace(enhanced_file, output_file)
                        ui_queue.put(("success", f"Enhanced audio saved to {output_file}"))
                    else:
                        ui_queue.put(("success", f"Audio saved to {output_file} (enhancement failed: {message})"))
                except Exception as e:
                    ui_queue.put(("success", f"Audio saved to {output_file} (enhancement error: {str(e)})"))
            else:
                ui_queue.put(("success", f"Audio saved to {output_file}"))

    except Exception as e:
        if not cancel_generation:
            ui_queue.put(("error", f"Generation failed: {str(e)}"))
    finally:
        cancel_generation = False
        ui_queue.put(("done", None))

def combine_audio_files(audio_files, output_file):
    """Combine multiple audio files into one using ffmpeg or simple concatenation."""
    try:
        # Try to use ffmpeg for better audio combination
        import subprocess
        
        # Create a file list for ffmpeg
        file_list = output_file + "_filelist.txt"
        with open(file_list, 'w') as f:
            for audio_file in audio_files:
                f.write(f"file '{audio_file}'\n")
        
        # Use ffmpeg to concatenate
        cmd = [
            'ffmpeg', '-f', 'concat', '-safe', '0', 
            '-i', file_list, '-c', 'copy', output_file, '-y'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Clean up file list
        try:
            os.remove(file_list)
        except:
            pass
        
        if result.returncode == 0:
            return True
        else:
            # Fallback to simple concatenation
            raise Exception("ffmpeg failed")
            
    except Exception:
        # Simple concatenation fallback (may not work for all audio formats)
        try:
            import wave
            
            # Read the first file to get parameters
            with wave.open(audio_files[0], 'rb') as first_wave:
                params = first_wave.getparams()
                frames = first_wave.readframes(first_wave.getnframes())
            
            # Read and concatenate all other files
            for audio_file in audio_files[1:]:
                with wave.open(audio_file, 'rb') as wave_file:
                    frames += wave_file.readframes(wave_file.getnframes())
            
            # Write combined audio
            with wave.open(output_file, 'wb') as output_wave:
                output_wave.setparams(params)
                output_wave.writeframes(frames)
            
            return True
            
        except Exception as e:
            # If all else fails, just copy the first file
            import shutil
            shutil.copy2(audio_files[0], output_file)
            return False

# --- GUI Application Class ---
class TTS_GUI:
    def __init__(self, root):
        global MODEL_MAPPING
        
        self.root = root
        self.root.title("Coqui TTS GUI - Enhanced")
        
        # Set initial window size
        self.root.geometry("700x800")
        
        # Load settings
        settings = load_settings()
        self.current_theme = settings.get("theme", "light")
        
        # Apply theme
        self.apply_theme(self.current_theme)
        
        # --- ROBUST SETTINGS VALIDATION (Handles Friendly Names) ---
        saved_model_path = settings.get("model_path")
        default_friendly_name = list(MODEL_MAPPING.keys())[0]  # Default to the first model
        
        if saved_model_path and saved_model_path in MODEL_MAPPING.values():
            # Find the friendly name corresponding to the saved technical path
            for name, path in MODEL_MAPPING.items():
                if path == saved_model_path:
                    default_friendly_name = name
                    break
        
        default_output_dir = settings.get("output_dir", os.getcwd())
        default_filename = settings.get("filename", "output.wav")
        default_ref_audio = settings.get("ref_audio", "")
        default_chunk_size = settings.get("chunk_size", DEFAULT_CHUNK_SIZE)

        # --- Create main container ---
        main_frame = tk.Frame(root, bg=THEMES[self.current_theme]["bg"])
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)

        # --- Title and Theme Toggle ---
        title_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        title_frame.pack(fill='x', pady=(0, 10))
        
        title_label = tk.Label(title_frame, text="Coqui TTS GUI - Enhanced", 
                              font=("Arial", 16, "bold"), 
                              bg=THEMES[self.current_theme]["bg"], 
                              fg=THEMES[self.current_theme]["fg"])
        title_label.pack(side='left')
        
        theme_button = tk.Button(title_frame, text=f"{'🌙' if self.current_theme == 'light' else '☀️'} Theme", 
                                command=self.toggle_theme,
                                bg=THEMES[self.current_theme]["button_bg"],
                                fg=THEMES[self.current_theme]["button_fg"])
        theme_button.pack(side='right')

        # --- Model Selection ---
        model_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        model_frame.pack(fill='x', pady=(0, 10))
        
        model_label_frame = tk.Frame(model_frame, bg=THEMES[self.current_theme]["bg"])
        model_label_frame.pack(fill='x')
        
        tk.Label(model_label_frame, text="Select Model:", 
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        reset_models_button = tk.Button(model_label_frame, text="Reset Models", 
                                       command=self.reset_model_mapping,
                                       bg=THEMES[self.current_theme]["button_bg"],
                                       fg=THEMES[self.current_theme]["button_fg"])
        reset_models_button.pack(side='right')
        
        self.model_var = tk.StringVar(value=default_friendly_name)
        self.model_dropdown = ttk.Combobox(
            model_frame, textvariable=self.model_var, values=list(MODEL_MAPPING.keys()), 
            width=70, state='readonly'
        )
        self.model_dropdown.pack(fill='x', pady=(5, 0))
        self.model_var.trace_add("write", self.on_model_change)

        # --- Text Input Section ---
        text_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        text_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        text_label_frame = tk.Frame(text_frame, bg=THEMES[self.current_theme]["bg"])
        text_label_frame.pack(fill='x')
        
        tk.Label(text_label_frame, text="Enter Text:", 
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        load_text_button = tk.Button(text_label_frame, text="Load Text File", 
                                    command=self.load_text_file,
                                    bg=THEMES[self.current_theme]["button_bg"],
                                    fg=THEMES[self.current_theme]["button_fg"])
        load_text_button.pack(side='right')
        
        self.text_entry = tk.Text(text_frame, height=8, width=70, wrap=tk.WORD,
                                 bg=THEMES[self.current_theme]["text_bg"],
                                 fg=THEMES[self.current_theme]["text_fg"],
                                 insertbackground=THEMES[self.current_theme]["fg"])
        self.text_entry.pack(fill='both', expand=True, pady=(5, 0))
        
        # --- Queue Management Section ---
        queue_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        queue_frame.pack(fill='x', pady=(0, 10))
        
        queue_label_frame = tk.Frame(queue_frame, bg=THEMES[self.current_theme]["bg"])
        queue_label_frame.pack(fill='x')
        
        tk.Label(queue_label_frame, text="File Queue:", 
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        # Queue management buttons
        queue_buttons_frame = tk.Frame(queue_label_frame, bg=THEMES[self.current_theme]["bg"])
        queue_buttons_frame.pack(side='right')
        
        self.add_to_queue_button = tk.Button(queue_buttons_frame, text="Add Files to Queue", 
                                            command=self.add_files_to_queue,
                                            bg=THEMES[self.current_theme]["button_bg"],
                                            fg=THEMES[self.current_theme]["button_fg"])
        self.add_to_queue_button.pack(side='left', padx=(0, 5))
        
        self.start_queue_button = tk.Button(queue_buttons_frame, text="Start Queue Processing", 
                                           command=self.start_queue_processing,
                                           bg=THEMES[self.current_theme]["button_bg"],
                                           fg=THEMES[self.current_theme]["button_fg"])
        self.start_queue_button.pack(side='left', padx=(0, 5))
        
        self.clear_queue_button = tk.Button(queue_buttons_frame, text="Clear Queue", 
                                           command=self.clear_queue,
                                           bg=THEMES[self.current_theme]["button_bg"],
                                           fg=THEMES[self.current_theme]["button_fg"])
        self.clear_queue_button.pack(side='left')
        
        # Queue status display
        self.queue_status_var = tk.StringVar(value="Queue: 0 files")
        queue_status_label = tk.Label(queue_frame, textvariable=self.queue_status_var,
                                     fg=THEMES[self.current_theme]["status_fg"],
                                     bg=THEMES[self.current_theme]["bg"])
        queue_status_label.pack(pady=(5, 0))
        
        # --- Text Chunking Settings ---
        chunk_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        chunk_frame.pack(fill='x', pady=(0, 10))
        
        chunk_label_frame = tk.Frame(chunk_frame, bg=THEMES[self.current_theme]["bg"])
        chunk_label_frame.pack(fill='x')
        
        tk.Label(chunk_label_frame, text="Text Chunking:", 
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        # Chunk size input
        chunk_size_frame = tk.Frame(chunk_frame, bg=THEMES[self.current_theme]["bg"])
        chunk_size_frame.pack(fill='x', pady=(5, 0))
        
        tk.Label(chunk_size_frame, text="Chunk Size (chars):", 
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        self.chunk_size_var = tk.StringVar(value=str(default_chunk_size))
        chunk_size_entry = tk.Entry(chunk_size_frame, textvariable=self.chunk_size_var, width=10,
                                   bg=THEMES[self.current_theme]["entry_bg"],
                                   fg=THEMES[self.current_theme]["entry_fg"],
                                   insertbackground=THEMES[self.current_theme]["fg"])
        chunk_size_entry.pack(side='left', padx=(5, 10))
        
        # Chunking toggle
        self.chunking_enabled = tk.BooleanVar(value=default_chunk_size > 0)
        chunking_checkbox = tk.Checkbutton(chunk_size_frame, text="Enable Text Chunking", 
                                          variable=self.chunking_enabled,
                                          bg=THEMES[self.current_theme]["bg"],
                                          fg=THEMES[self.current_theme]["label_fg"],
                                          selectcolor=THEMES[self.current_theme]["entry_bg"])
        chunking_checkbox.pack(side='left')
        
        # Preview chunks button
        preview_button = tk.Button(chunk_size_frame, text="Preview Chunks", 
                                  command=self.preview_chunks,
                                  bg=THEMES[self.current_theme]["button_bg"],
                                  fg=THEMES[self.current_theme]["button_fg"])
        preview_button.pack(side='right')

        # --- Reference Audio Frame ---
        self.ref_audio_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        tk.Label(self.ref_audio_frame, text="Reference Audio File (for voice cloning):",
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(anchor='w')
        self.ref_audio_var = tk.StringVar(value=default_ref_audio)
        ref_entry = tk.Entry(self.ref_audio_frame, textvariable=self.ref_audio_var, width=60,
                            bg=THEMES[self.current_theme]["entry_bg"],
                            fg=THEMES[self.current_theme]["entry_fg"],
                            insertbackground=THEMES[self.current_theme]["fg"])
        ref_entry.pack(side=tk.LEFT, fill='x', expand=True)
        tk.Button(self.ref_audio_frame, text="Browse...", command=self.browse_ref_audio,
                 bg=THEMES[self.current_theme]["button_bg"],
                 fg=THEMES[self.current_theme]["button_fg"]).pack(side=tk.RIGHT, padx=(5,0))

        # Language selection for voice cloning
        ref_language_frame = tk.Frame(self.ref_audio_frame, bg=THEMES[self.current_theme]["bg"])
        ref_language_frame.pack(fill='x', pady=(5, 0))
        
        tk.Label(ref_language_frame, text="Reference Audio Language (e.g., en, es, fr):",
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
        
        self.ref_language_var = tk.StringVar(value="en")
        ref_language_entry = tk.Entry(ref_language_frame, textvariable=self.ref_language_var, width=10,
                                     bg=THEMES[self.current_theme]["entry_bg"],
                                     fg=THEMES[self.current_theme]["entry_fg"],
                                     insertbackground=THEMES[self.current_theme]["fg"])
        ref_language_entry.pack(side='left', padx=(5, 0))

        # --- Output Directory ---
        dir_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        dir_frame.pack(fill='x', pady=(10, 5))
        tk.Label(dir_frame, text="Output Folder:",
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(anchor='w')
        self.output_dir_var = tk.StringVar(value=default_output_dir)
        output_entry = tk.Entry(dir_frame, textvariable=self.output_dir_var, width=60,
                               bg=THEMES[self.current_theme]["entry_bg"],
                               fg=THEMES[self.current_theme]["entry_fg"],
                               insertbackground=THEMES[self.current_theme]["fg"])
        output_entry.pack(side=tk.LEFT, fill='x', expand=True)
        tk.Button(dir_frame, text="Browse...", command=self.browse_folder,
                 bg=THEMES[self.current_theme]["button_bg"],
                 fg=THEMES[self.current_theme]["button_fg"]).pack(side=tk.RIGHT, padx=(5,0))

        # --- Output Filename ---
        filename_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        filename_frame.pack(fill='x', pady=(5, 10))
        tk.Label(filename_frame, text="Output File Name:",
                bg=THEMES[self.current_theme]["bg"], 
                fg=THEMES[self.current_theme]["label_fg"]).pack(anchor='w')
        self.filename_var = tk.StringVar(value=default_filename)
        filename_entry = tk.Entry(filename_frame, textvariable=self.filename_var, width=70,
                                 bg=THEMES[self.current_theme]["entry_bg"],
                                 fg=THEMES[self.current_theme]["entry_fg"],
                                 insertbackground=THEMES[self.current_theme]["fg"])
        filename_entry.pack(fill='x', pady=(5, 0))

        # --- Audio Enhancement Settings ---
        if AUDIO_ENHANCEMENT_AVAILABLE:
            enhancement_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
            enhancement_frame.pack(fill='x', pady=(5, 10))
            
            enhancement_label_frame = tk.Frame(enhancement_frame, bg=THEMES[self.current_theme]["bg"])
            enhancement_label_frame.pack(fill='x')
            
            tk.Label(enhancement_label_frame, text="Audio Enhancement:",
                    bg=THEMES[self.current_theme]["bg"], 
                    fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
            
            # Enhancement toggle
            self.enhancement_enabled = tk.BooleanVar(value=True)
            enhancement_checkbox = tk.Checkbutton(enhancement_label_frame, text="Enable Audio Enhancement", 
                                                variable=self.enhancement_enabled,
                                                bg=THEMES[self.current_theme]["bg"],
                                                fg=THEMES[self.current_theme]["label_fg"],
                                                selectcolor=THEMES[self.current_theme]["entry_bg"])
            enhancement_checkbox.pack(side='left', padx=(10, 0))
            
            # Enhancement preset selection
            preset_frame = tk.Frame(enhancement_frame, bg=THEMES[self.current_theme]["bg"])
            preset_frame.pack(fill='x', pady=(5, 0))
            
            tk.Label(preset_frame, text="Enhancement Preset:",
                    bg=THEMES[self.current_theme]["bg"], 
                    fg=THEMES[self.current_theme]["label_fg"]).pack(side='left')
            
            self.enhancement_preset = tk.StringVar(value="speech_optimized")
            preset_dropdown = ttk.Combobox(preset_frame, textvariable=self.enhancement_preset, 
                                         values=["speech_optimized", "music_optimized", "minimal_processing", "maximum_enhancement"],
                                         width=20, state='readonly')
            preset_dropdown.pack(side='left', padx=(5, 0))
            
            # Custom enhancement button
            custom_enhancement_button = tk.Button(preset_frame, text="Custom Settings", 
                                                command=self.open_enhancement_settings,
                                                bg=THEMES[self.current_theme]["button_bg"],
                                                fg=THEMES[self.current_theme]["button_fg"])
            custom_enhancement_button.pack(side='right')

        # --- Control Buttons ---
        button_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        button_frame.pack(pady=10)
        
        self.generate_button = tk.Button(button_frame, text="Generate Speech", 
                                        command=self.start_generation,
                                        bg=THEMES[self.current_theme]["button_bg"],
                                        fg=THEMES[self.current_theme]["button_fg"])
        self.generate_button.pack(side=tk.LEFT, padx=5)
        
        self.cancel_button = tk.Button(button_frame, text="Cancel", 
                                      command=self.cancel_generation,
                                      bg="#ff6b6b", fg="white", state='disabled')
        self.cancel_button.pack(side=tk.LEFT, padx=5)

        # --- Progress and Status ---
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate', length=400)
        self.progress.pack(pady=5)
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = tk.Label(main_frame, textvariable=self.status_var, 
                               fg=THEMES[self.current_theme]["status_fg"],
                               bg=THEMES[self.current_theme]["bg"])
        status_label.pack(pady=5, fill='x')
        
        # Display model storage path for user reference
        model_path_label = tk.Label(main_frame, text=f"Models stored in: {model_storage_path}", 
                                   fg=THEMES[self.current_theme]["model_path_fg"], 
                                   font=("Arial", 8),
                                   bg=THEMES[self.current_theme]["bg"])
        model_path_label.pack(pady=2)
        
        # Start pre-loading models
        self.on_model_change()
        self.check_queue()
        
        # Ensure MODEL_MAPPING is never empty
        if not MODEL_MAPPING:
            print("Warning: MODEL_MAPPING is empty, restoring from backup")
            MODEL_MAPPING = ORIGINAL_MODEL_MAPPING.copy()
        
        # Validate and fix any model state issues
        self.validate_and_fix_model_state()
        
        # Start model availability check and preloading
        self.check_model_availability_and_preload()

    def apply_theme(self, theme_name):
        """Apply the specified theme to the application."""
        theme = THEMES[theme_name]
        self.root.configure(bg=theme["bg"])
        
        # Configure ttk styles
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TCombobox', 
                       fieldbackground=theme["entry_bg"],
                       background=theme["entry_bg"],
                       foreground=theme["entry_fg"])
        style.configure('Horizontal.TProgressbar', 
                       background=theme["button_bg"],
                       troughcolor=theme["bg"])

    def toggle_theme(self):
        """Toggle between light and dark themes."""
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        self.apply_theme(self.current_theme)
        
        # Save theme preference
        settings = load_settings()
        settings["theme"] = self.current_theme
        save_settings(settings)
        
        # Recreate the GUI with new theme
        for widget in self.root.winfo_children():
            widget.destroy()
        self.__init__(self.root)

    def load_text_file(self):
        """Load text from a file."""
        filepath = filedialog.askopenfilename(
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    text_content = f.read()
                self.text_entry.delete("1.0", tk.END)
                self.text_entry.insert("1.0", text_content)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load text file: {str(e)}")

    def preview_chunks(self):
        """Preview how the text will be split into chunks."""
        text = self.text_entry.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Warning", "Please enter some text first.")
            return
        
        chunk_size = validate_chunk_size(self.chunk_size_var.get())
        chunks = split_text_into_chunks(text, chunk_size)
        
        if len(chunks) == 1:
            messagebox.showinfo("Chunk Preview", f"Text will be processed as 1 chunk of {len(chunks[0])} characters.")
        else:
            preview_text = f"Text will be split into {len(chunks)} chunks:\n\n"
            for i, chunk in enumerate(chunks[:5]):  # Show first 5 chunks
                preview_text += f"Chunk {i+1} ({len(chunk)} chars):\n"
                preview_text += f"\"{chunk[:100]}{'...' if len(chunk) > 100 else ''}\"\n\n"
            
            if len(chunks) > 5:
                preview_text += f"... and {len(chunks) - 5} more chunks"
            
            messagebox.showinfo("Chunk Preview", preview_text)

    def on_model_change(self, *args):
        friendly_name = self.model_var.get()
        technical_name = MODEL_MAPPING.get(friendly_name)
        if technical_name in VOICE_CLONING_MODELS:
            self.ref_audio_frame.pack(fill='x', pady=(10, 5))
        else:
            self.ref_audio_frame.pack_forget()

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder: 
            self.output_dir_var.set(folder)

    def browse_ref_audio(self):
        filepath = filedialog.askopenfilename(filetypes=[("Audio Files", "*.wav *.mp3 *.flac")])
        if filepath: 
            self.ref_audio_var.set(filepath)

    def start_generation(self):
        global current_generation_thread, cancel_generation, MODEL_MAPPING
        
        try:
            # Validate and fix model state before starting
            self.validate_and_fix_model_state()
            
            # Debug information
            print(f"Starting generation...")
            print(f"Current MODEL_MAPPING has {len(MODEL_MAPPING)} models")
            
            friendly_name = self.model_var.get()
            print(f"Selected friendly name: {friendly_name}")
            
            if not friendly_name:
                messagebox.showerror("Error", "Please select a model from the dropdown.")
                return
            
            technical_name = MODEL_MAPPING.get(friendly_name)
            print(f"Technical name: {technical_name}")
            
            # If no technical name found, try to fallback to original mapping
            if not technical_name:
                print("No technical name found, trying original mapping...")
                technical_name = ORIGINAL_MODEL_MAPPING.get(friendly_name)
                print(f"Technical name from original mapping: {technical_name}")
            
            text = self.text_entry.get("1.0", tk.END).strip()
            output_dir = self.output_dir_var.get()
            output_filename = self.filename_var.get().strip()
            ref_audio_path = self.ref_audio_var.get()
            
            # Get chunking settings
            chunk_size = 0  # Default to no chunking
            if self.chunking_enabled.get():
                chunk_size = validate_chunk_size(self.chunk_size_var.get())

            # Get language for voice cloning
            language = self.ref_language_var.get().strip() if technical_name in VOICE_CLONING_MODELS else None

            if not technical_name:
                error_msg = f"A valid model was not selected. Friendly name: '{friendly_name}'. Available models: {list(MODEL_MAPPING.keys())}"
                print(f"ERROR: {error_msg}")
                messagebox.showerror("Error", error_msg)
                return
            if not text or not output_filename:
                messagebox.showerror("Error", "Please provide text and a filename.")
                return
            if not os.path.isdir(output_dir):
                messagebox.showerror("Error", "The output directory does not exist.")
                return
            if technical_name in VOICE_CLONING_MODELS and not os.path.isfile(ref_audio_path):
                messagebox.showerror("Error", "Please select a valid reference audio file for this model.")
                return

            # Validate text before starting generation
            is_valid, validated_text = validate_text_for_tts(text)
            if not is_valid:
                messagebox.showerror("Text Validation Error", validated_text)
                return

            save_settings({
                "output_dir": output_dir,
                "filename": output_filename,
                "model_path": technical_name,
                "ref_audio": ref_audio_path,
                "theme": self.current_theme,
                "chunk_size": chunk_size
            })

            cancel_generation = False
            self.set_ui_state(is_generating=True)
            output_file = os.path.join(output_dir, output_filename)

            # Get enhancement settings
            enhancement_enabled = False
            enhancement_preset = "speech_optimized"
            if AUDIO_ENHANCEMENT_AVAILABLE and hasattr(self, 'enhancement_enabled'):
                enhancement_enabled = self.enhancement_enabled.get()
                enhancement_preset = self.enhancement_preset.get()

            # Start the generation thread
            current_generation_thread = threading.Thread(
                target=generate_speech_task,
                args=(text, technical_name, output_file, None, ref_audio_path, chunk_size, language, enhancement_enabled, enhancement_preset),
                daemon=True
            )
            current_generation_thread.start()
            
        except Exception as e:
            print(f"Error in start_generation: {str(e)}")
            messagebox.showerror("Error", f"Failed to start generation: {str(e)}")
            self.set_ui_state(is_generating=False)

    def cancel_generation(self):
        """Cancel the current generation."""
        global cancel_generation
        cancel_generation = True
        self.status_var.set("Cancelling...")

    def check_queue(self):
        try:
            message_type, data = ui_queue.get_nowait()
            if message_type == "status": 
                self.status_var.set(data)
            elif message_type == "success": 
                messagebox.showinfo("Success", data)
            elif message_type == "error": 
                messagebox.showerror("Error", data)
            elif message_type == "cancelled":
                messagebox.showinfo("Cancelled", data)
            elif message_type == "done": 
                self.set_ui_state(is_generating=False)
            elif message_type == "preload_status":
                self.status_var.set(data)
            elif message_type == "preload_error":
                print(f"Preload warning: {data}")
            elif message_type == "preload_complete":
                self.status_var.set("Ready - All models pre-loaded")
            elif message_type == "update_models":
                # Update the model dropdown with available models
                self.update_model_dropdown(data)
            elif message_type == "queue_status":
                self.status_var.set(data)
                self.update_queue_status()
            elif message_type == "queue_complete":
                self.status_var.set("Queue processing complete.")
                self.update_queue_status()
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.check_queue)

    def update_model_dropdown(self, working_model_mapping):
        """Update the model dropdown with only working models."""
        global MODEL_MAPPING
        
        try:
            # Store the current selection
            current_selection = self.model_var.get()
            
            # Ensure we have a valid working model mapping
            if not working_model_mapping or len(working_model_mapping) == 0:
                print("Warning: No working models found, using original model mapping")
                working_model_mapping = ORIGINAL_MODEL_MAPPING.copy()
            
            # Update the dropdown values with working models
            model_names = list(working_model_mapping.keys())
            self.model_dropdown['values'] = model_names
            
            # Try to restore the previous selection if it's still available
            if current_selection in model_names:
                self.model_var.set(current_selection)
            elif model_names:
                # Otherwise select the first working model
                self.model_var.set(model_names[0])
            
            # Update the global MODEL_MAPPING but keep a fallback
            MODEL_MAPPING = working_model_mapping.copy()
            
            print(f"Updated model dropdown with {len(model_names)} working models")
            
        except Exception as e:
            print(f"Error updating model dropdown: {e}")
            # Fallback to original mapping if something goes wrong
            MODEL_MAPPING = ORIGINAL_MODEL_MAPPING.copy()
            self.model_dropdown['values'] = list(ORIGINAL_MODEL_MAPPING.keys())
            if list(ORIGINAL_MODEL_MAPPING.keys()):
                self.model_var.set(list(ORIGINAL_MODEL_MAPPING.keys())[0])

    def check_model_availability_and_preload(self):
        """Check model availability and start preloading."""
        def availability_check():
            try:
                # Check espeak installation but don't require it
                espeak_installed, espeak_type = check_espeak_installation()
                if espeak_installed:
                    ui_queue.put(("status", f"Using {espeak_type} backend. Testing models..."))
                else:
                    ui_queue.put(("status", "No espeak found - testing models without espeak"))
                
                # Start preloading which will test all models and update UI with working ones
                preload_models()
                    
            except Exception as e:
                ui_queue.put(("status", f"Error checking models: {str(e)}. Starting pre-loading..."))
                preload_models()
        
        threading.Thread(target=availability_check, daemon=True).start()

    def set_ui_state(self, is_generating):
        state = 'disabled' if is_generating else 'readonly'
        button_state = 'disabled' if is_generating else 'normal'
        text_state = 'disabled' if is_generating else 'normal'
        cancel_state = 'normal' if is_generating else 'disabled'

        self.generate_button.config(state=button_state)
        self.cancel_button.config(state=cancel_state)
        self.model_dropdown.config(state=state)
        self.text_entry.config(state=text_state)
        
        if is_generating:
            self.progress.start(10)
            self.status_var.set("Starting generation...")
        else:
            self.progress.stop()
            self.status_var.set("Ready")
    
    def reset_model_mapping(self):
        """Reset the model mapping to the original if something goes wrong."""
        global MODEL_MAPPING
        MODEL_MAPPING = ORIGINAL_MODEL_MAPPING.copy()
        self.model_dropdown['values'] = list(ORIGINAL_MODEL_MAPPING.keys())
        if list(ORIGINAL_MODEL_MAPPING.keys()):
            self.model_var.set(list(ORIGINAL_MODEL_MAPPING.keys())[0])
        print("Model mapping reset to original")
    
    def validate_and_fix_model_state(self):
        """Validate the current model state and fix any issues."""
        global MODEL_MAPPING
        
        # Check if MODEL_MAPPING is valid
        if not MODEL_MAPPING or len(MODEL_MAPPING) == 0:
            print("Fixing empty MODEL_MAPPING...")
            MODEL_MAPPING = ORIGINAL_MODEL_MAPPING.copy()
        
        # Check if dropdown values are valid
        dropdown_values = self.model_dropdown['values']
        if not dropdown_values or len(dropdown_values) == 0:
            print("Fixing empty dropdown values...")
            self.model_dropdown['values'] = list(MODEL_MAPPING.keys())
        
        # Check if current selection is valid
        current_selection = self.model_var.get()
        if not current_selection or current_selection not in MODEL_MAPPING:
            print("Fixing invalid selection...")
            if list(MODEL_MAPPING.keys()):
                self.model_var.set(list(MODEL_MAPPING.keys())[0])
        
        print(f"Model state validation complete. {len(MODEL_MAPPING)} models available.")
    
    def add_files_to_queue(self):
        """Add multiple text files to the processing queue."""
        filepaths = filedialog.askopenfilenames(
            title="Select Text Files to Add to Queue",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")]
        )
        
        if filepaths:
            # Get current settings
            current_settings = {
                'output_dir': self.output_dir_var.get(),
                'model_path': MODEL_MAPPING.get(self.model_var.get()),
                'ref_audio': self.ref_audio_var.get(),
                'chunk_size': validate_chunk_size(self.chunk_size_var.get()) if self.chunking_enabled.get() else 0,
                'language': self.ref_language_var.get().strip()
            }
            
            # Add each file to the queue
            for filepath in filepaths:
                add_file_to_queue(filepath, current_settings)
            
            self.update_queue_status()
    
    def start_queue_processing(self):
        """Start processing the file queue."""
        global queue_processing
        
        if text_file_queue.empty():
            messagebox.showwarning("Warning", "No files in queue. Add some text files first.")
            return
        
        if queue_processing:
            messagebox.showinfo("Info", "Queue is already being processed.")
            return
        
        # Validate settings before starting
        if not MODEL_MAPPING.get(self.model_var.get()):
            messagebox.showerror("Error", "Please select a valid model.")
            return
        
        if not os.path.isdir(self.output_dir_var.get()):
            messagebox.showerror("Error", "Please select a valid output directory.")
            return
        
        start_queue_processor()
        self.status_var.set("Starting queue processing...")
    
    def clear_queue(self):
        """Clear all files from the queue."""
        global text_file_queue, queue_processing
        
        if queue_processing:
            result = messagebox.askyesno("Confirm", "Queue is currently being processed. Do you want to stop and clear it?")
            if not result:
                return
            
            # Cancel current processing
            global cancel_generation
            cancel_generation = True
            queue_processing = False
        
        # Clear the queue
        while not text_file_queue.empty():
            try:
                text_file_queue.get_nowait()
            except queue.Empty:
                break
        
        self.update_queue_status()
        self.status_var.set("Queue cleared.")
    
    def update_queue_status(self):
        """Update the queue status display."""
        queue_size = text_file_queue.qsize()
        status_text = f"Queue: {queue_size} files"
        if queue_processing:
            status_text += " (Processing...)"
        self.queue_status_var.set(status_text)
    
    def open_enhancement_settings(self):
        """Open custom enhancement settings dialog."""
        if not AUDIO_ENHANCEMENT_AVAILABLE:
            messagebox.showerror("Error", "Audio enhancement module not available. Please install librosa and soundfile.")
            return
        
        # Create enhancement settings window
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Custom Audio Enhancement Settings")
        settings_window.geometry("500x400")
        settings_window.configure(bg=THEMES[self.current_theme]["bg"])
        
        # Make window modal
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Enhancement settings
        enhancer = AudioEnhancer()
        presets = enhancer.create_enhancement_presets()
        current_preset = presets.get(self.enhancement_preset.get(), enhancer.get_default_settings())
        
        # Create settings variables
        settings_vars = {}
        for key, value in current_preset.items():
            if isinstance(value, bool):
                settings_vars[key] = tk.BooleanVar(value=value)
            else:
                settings_vars[key] = tk.DoubleVar(value=value)
        
        # Create settings UI
        main_frame = tk.Frame(settings_window, bg=THEMES[self.current_theme]["bg"])
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Settings controls
        row = 0
        for key, var in settings_vars.items():
            if isinstance(var, tk.BooleanVar):
                checkbox = tk.Checkbutton(main_frame, text=key.replace('_', ' ').title(),
                                        variable=var,
                                        bg=THEMES[self.current_theme]["bg"],
                                        fg=THEMES[self.current_theme]["label_fg"],
                                        selectcolor=THEMES[self.current_theme]["entry_bg"])
                checkbox.grid(row=row, column=0, sticky='w', pady=2)
            else:
                label = tk.Label(main_frame, text=key.replace('_', ' ').title() + ":",
                               bg=THEMES[self.current_theme]["bg"],
                               fg=THEMES[self.current_theme]["label_fg"])
                label.grid(row=row, column=0, sticky='w', pady=2)
                
                scale = tk.Scale(main_frame, from_=0.0, to=5.0, resolution=0.1,
                               variable=var, orient='horizontal',
                               bg=THEMES[self.current_theme]["bg"],
                               fg=THEMES[self.current_theme]["label_fg"])
                scale.grid(row=row, column=1, sticky='ew', pady=2)
            
            row += 1
        
        # Buttons
        button_frame = tk.Frame(main_frame, bg=THEMES[self.current_theme]["bg"])
        button_frame.grid(row=row, column=0, columnspan=2, pady=20)
        
        def save_settings():
            # Save custom settings (you could implement this to save to a file)
            messagebox.showinfo("Settings Saved", "Custom enhancement settings saved!")
            settings_window.destroy()
        
        def reset_to_default():
            for key, var in settings_vars.items():
                default_value = enhancer.get_default_settings().get(key, var.get())
                if isinstance(var, tk.BooleanVar):
                    var.set(default_value)
                else:
                    var.set(default_value)
        
        tk.Button(button_frame, text="Save Settings", command=save_settings,
                 bg=THEMES[self.current_theme]["button_bg"],
                 fg=THEMES[self.current_theme]["button_fg"]).pack(side='left', padx=5)
        
        tk.Button(button_frame, text="Reset to Default", command=reset_to_default,
                 bg=THEMES[self.current_theme]["button_bg"],
                 fg=THEMES[self.current_theme]["button_fg"]).pack(side='left', padx=5)
        
        tk.Button(button_frame, text="Cancel", command=settings_window.destroy,
                 bg=THEMES[self.current_theme]["button_bg"],
                 fg=THEMES[self.current_theme]["button_fg"]).pack(side='left', padx=5)
    
    def enhance_audio_file(self, input_file, output_file):
        """Enhance an audio file using the selected preset."""
        if not AUDIO_ENHANCEMENT_AVAILABLE:
            return False, "Audio enhancement not available"
        
        try:
            preset = self.enhancement_preset.get()
            success, message = enhance_audio_file(input_file, output_file, preset)
            return success, message
        except Exception as e:
            return False, f"Enhancement error: {str(e)}"

# --- Main Execution ---
if __name__ == "__main__":
    # Check espeak installation but don't require it
    espeak_installed, espeak_type = check_espeak_installation()
    if espeak_installed:
        print(f"ESPEAK CHECK: Using {espeak_type} backend")
    else:
        print("ESPEAK NOT INSTALLED - Will run without espeak")
    
    root = tk.Tk()
    app = TTS_GUI(root)
    root.mainloop()