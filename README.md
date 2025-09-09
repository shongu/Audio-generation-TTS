# CoquiTTS - Text-to-Speech GUI Application

A powerful Text-to-Speech application built with Python and Tkinter, featuring Coqui TTS for high-quality speech synthesis.

## Features

- **Multiple TTS Models**: Support for various Coqui TTS models including VCTK, YourTTS, and more
- **Smart File Naming**: Intelligent filename generation based on text content
- **Batch Processing**: Queue system for processing multiple text files
- **Reference Audio**: Voice cloning capabilities with reference audio files
- **Modern UI**: Clean, responsive interface with light/dark theme support
- **Cross-platform**: Works on Windows, macOS, and Linux

## Installation

### Prerequisites

- Python 3.7 or higher
- FFmpeg (included in the project)

### Setup

1. Clone the repository:
```bash
git clone https://github.com/shongu/Audio-generation-TTS.git
cd Audio-generation-TTS
```

2. Install required Python packages:
```bash
pip install TTS torch torchaudio
```

3. Run the application:
```bash
python tts_gui.py
```

## Usage

### Basic Text-to-Speech

1. Select a TTS model from the dropdown
2. Enter your text in the text area
3. Choose an output directory
4. Click "Generate Speech"

### Batch Processing

1. Click "Add Files to Queue" to select multiple text files
2. Configure your TTS settings
3. Click "Start Queue Processing" to process all files

### Voice Cloning

1. Select a model that supports voice cloning (e.g., YourTTS)
2. Provide a reference audio file
3. Generate speech with the cloned voice

## Models

The application supports various Coqui TTS models:

- **VCTK**: Multi-speaker English TTS
- **YourTTS**: Voice cloning and multi-language support
- **Tacotron2**: High-quality speech synthesis
- **FastSpeech2**: Fast speech generation

## Configuration

Settings are automatically saved and restored between sessions. You can configure:

- Default output directory
- Model selection
- Audio quality settings
- Theme preferences

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## License

This project is open source and available under the MIT License.

## Acknowledgments

- [Coqui TTS](https://github.com/coqui-ai/TTS) for the speech synthesis engine
- [FFmpeg](https://ffmpeg.org/) for audio processing capabilities
