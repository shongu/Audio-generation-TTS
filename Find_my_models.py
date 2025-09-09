from TTS.api import TTS
import os

try:
    # This initializes the TTS manager, which knows the model path.
    print("Initializing TTS to find the model path...")
    tts = TTS()

    # Get the directory from the TTS manager object.
    models_directory = tts.manager.models_dir

    print("\n" + "="*50)
    print(f"? SUCCESS! Your models are located in this exact folder:")
    print(models_directory)
    print("="*50 + "\n")

    # Bonus: Check if the directory actually exists
    if os.path.exists(models_directory):
        print("Folder status: Found!")
    else:
        print("Folder status: NOT FOUND! (This is very unusual)")

except Exception as e:
    print(f"\n? An error occurred: {e}")
    print("This might happen if a model couldn't be downloaded.")