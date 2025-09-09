#!/usr/bin/env python3
"""
Audio Enhancement Module for CoquiTTS
Provides various audio quality improvement techniques using code
"""

import numpy as np
import librosa
import soundfile as sf
import scipy.signal
from scipy.ndimage import gaussian_filter1d
import os

class AudioEnhancer:
    """Audio enhancement class with various quality improvement techniques"""
    
    def __init__(self):
        self.sample_rate = 22050  # Default sample rate for TTS
        
    def enhance_audio(self, input_file, output_file, enhancement_settings=None):
        """
        Main function to enhance audio quality
        
        Args:
            input_file (str): Path to input audio file
            output_file (str): Path to output enhanced audio file
            enhancement_settings (dict): Dictionary of enhancement settings
        """
        if enhancement_settings is None:
            enhancement_settings = self.get_default_settings()
        
        try:
            # Load audio
            audio, sr = librosa.load(input_file, sr=self.sample_rate)
            
            # Apply enhancements
            enhanced_audio = audio.copy()
            
            # 1. Normalize audio
            if enhancement_settings.get('normalize', True):
                enhanced_audio = self.normalize_audio(enhanced_audio)
            
            # 2. Reduce noise
            if enhancement_settings.get('noise_reduction', True):
                enhanced_audio = self.reduce_noise(enhanced_audio)
            
            # 3. Enhance clarity
            if enhancement_settings.get('enhance_clarity', True):
                enhanced_audio = self.enhance_clarity(enhanced_audio)
            
            # 4. Apply EQ
            if enhancement_settings.get('apply_eq', True):
                enhanced_audio = self.apply_equalizer(enhanced_audio, sr)
            
            # 5. Smooth transitions
            if enhancement_settings.get('smooth_transitions', True):
                enhanced_audio = self.smooth_transitions(enhanced_audio)
            
            # 6. Boost speech frequencies
            if enhancement_settings.get('boost_speech', True):
                enhanced_audio = self.boost_speech_frequencies(enhanced_audio, sr)
            
            # 7. Apply compression
            if enhancement_settings.get('apply_compression', True):
                enhanced_audio = self.apply_compression(enhanced_audio)
            
            # 8. Final normalization
            enhanced_audio = self.normalize_audio(enhanced_audio)
            
            # Save enhanced audio
            sf.write(output_file, enhanced_audio, sr)
            
            return True, "Audio enhanced successfully"
            
        except Exception as e:
            return False, f"Error enhancing audio: {str(e)}"
    
    def get_default_settings(self):
        """Get default enhancement settings"""
        return {
            'normalize': True,
            'noise_reduction': True,
            'enhance_clarity': True,
            'apply_eq': True,
            'smooth_transitions': True,
            'boost_speech': True,
            'apply_compression': True,
            'eq_low_gain': 0.5,      # Low frequency boost
            'eq_mid_gain': 1.2,      # Mid frequency boost
            'eq_high_gain': 1.5,     # High frequency boost
            'compression_ratio': 3.0, # Compression ratio
            'compression_threshold': 0.3, # Compression threshold
            'noise_reduction_strength': 0.1, # Noise reduction strength
        }
    
    def normalize_audio(self, audio):
        """Normalize audio to prevent clipping and ensure consistent volume"""
        # Remove DC offset
        audio = audio - np.mean(audio)
        
        # Normalize to prevent clipping
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            audio = audio / max_val * 0.95  # Leave some headroom
        
        return audio
    
    def reduce_noise(self, audio, strength=0.1):
        """Reduce background noise using spectral gating"""
        # Compute STFT
        stft = librosa.stft(audio)
        magnitude = np.abs(stft)
        phase = np.angle(stft)
        
        # Estimate noise floor
        noise_floor = np.percentile(magnitude, 20, axis=1, keepdims=True)
        
        # Apply spectral gating
        gate = magnitude > (noise_floor * (1 + strength))
        magnitude_clean = magnitude * gate
        
        # Reconstruct audio
        stft_clean = magnitude_clean * np.exp(1j * phase)
        audio_clean = librosa.istft(stft_clean)
        
        return audio_clean
    
    def enhance_clarity(self, audio):
        """Enhance speech clarity using spectral enhancement"""
        # Compute STFT
        stft = librosa.stft(audio)
        magnitude = np.abs(stft)
        phase = np.angle(stft)
        
        # Apply spectral enhancement
        # Emphasize formants and reduce spectral valleys
        enhanced_magnitude = np.power(magnitude, 0.7) * np.power(magnitude, 0.3)
        
        # Reconstruct audio
        stft_enhanced = enhanced_magnitude * np.exp(1j * phase)
        audio_enhanced = librosa.istft(stft_enhanced)
        
        return audio_enhanced
    
    def apply_equalizer(self, audio, sr, low_gain=0.5, mid_gain=1.2, high_gain=1.5):
        """Apply simple 3-band equalizer"""
        # Design filters
        nyquist = sr / 2
        
        # Low-pass filter for low frequencies
        low_cutoff = 300
        low_b, low_a = scipy.signal.butter(4, low_cutoff / nyquist, btype='low')
        
        # Band-pass filter for mid frequencies
        mid_low = 300
        mid_high = 3000
        mid_b, mid_a = scipy.signal.butter(4, [mid_low / nyquist, mid_high / nyquist], btype='band')
        
        # High-pass filter for high frequencies
        high_cutoff = 3000
        high_b, high_a = scipy.signal.butter(4, high_cutoff / nyquist, btype='high')
        
        # Apply filters
        low_freq = scipy.signal.filtfilt(low_b, low_a, audio) * low_gain
        mid_freq = scipy.signal.filtfilt(mid_b, mid_a, audio) * mid_gain
        high_freq = scipy.signal.filtfilt(high_b, high_a, audio) * high_gain
        
        # Combine frequencies
        eq_audio = low_freq + mid_freq + high_freq
        
        return eq_audio
    
    def smooth_transitions(self, audio):
        """Smooth audio transitions to reduce artifacts"""
        # Apply gentle smoothing
        smoothed = gaussian_filter1d(audio, sigma=0.5)
        
        # Blend with original to maintain clarity
        blended = 0.7 * audio + 0.3 * smoothed
        
        return blended
    
    def boost_speech_frequencies(self, audio, sr):
        """Boost frequencies important for speech intelligibility"""
        # Speech formants are typically in 200-4000 Hz range
        nyquist = sr / 2
        
        # Design a gentle boost filter for speech frequencies
        # Boost around 1-3 kHz (important for consonants)
        center_freq = 2000
        bandwidth = 1000
        
        # Create a gentle bell curve boost
        b, a = scipy.signal.iirpeak(center_freq / nyquist, Q=2, gain=3)
        
        # Apply the boost
        boosted = scipy.signal.filtfilt(b, a, audio)
        
        # Blend with original
        result = 0.8 * audio + 0.2 * boosted
        
        return result
    
    def apply_compression(self, audio, ratio=3.0, threshold=0.3):
        """Apply dynamic range compression"""
        # Simple compression algorithm
        compressed = audio.copy()
        
        # Find samples above threshold
        above_threshold = np.abs(audio) > threshold
        
        # Apply compression to samples above threshold
        compressed[above_threshold] = np.sign(audio[above_threshold]) * (
            threshold + (np.abs(audio[above_threshold]) - threshold) / ratio
        )
        
        return compressed
    
    def enhance_with_advanced_techniques(self, audio, sr):
        """Apply advanced enhancement techniques"""
        # 1. Harmonic-percussive separation
        y_harmonic, y_percussive = librosa.effects.hpss(audio)
        
        # Enhance harmonic content (speech)
        y_harmonic_enhanced = self.enhance_clarity(y_harmonic)
        
        # Reduce percussive artifacts
        y_percussive_reduced = y_percussive * 0.3
        
        # Recombine
        enhanced = y_harmonic_enhanced + y_percussive_reduced
        
        return enhanced
    
    def create_enhancement_presets(self):
        """Create different enhancement presets for different use cases"""
        presets = {
            'speech_optimized': {
                'normalize': True,
                'noise_reduction': True,
                'enhance_clarity': True,
                'apply_eq': True,
                'smooth_transitions': True,
                'boost_speech': True,
                'apply_compression': True,
                'eq_low_gain': 0.8,
                'eq_mid_gain': 1.5,
                'eq_high_gain': 1.8,
                'compression_ratio': 4.0,
                'compression_threshold': 0.2,
                'noise_reduction_strength': 0.15,
            },
            'music_optimized': {
                'normalize': True,
                'noise_reduction': False,
                'enhance_clarity': False,
                'apply_eq': True,
                'smooth_transitions': True,
                'boost_speech': False,
                'apply_compression': True,
                'eq_low_gain': 1.2,
                'eq_mid_gain': 1.0,
                'eq_high_gain': 1.1,
                'compression_ratio': 2.0,
                'compression_threshold': 0.4,
                'noise_reduction_strength': 0.05,
            },
            'minimal_processing': {
                'normalize': True,
                'noise_reduction': False,
                'enhance_clarity': False,
                'apply_eq': False,
                'smooth_transitions': False,
                'boost_speech': False,
                'apply_compression': False,
            },
            'maximum_enhancement': {
                'normalize': True,
                'noise_reduction': True,
                'enhance_clarity': True,
                'apply_eq': True,
                'smooth_transitions': True,
                'boost_speech': True,
                'apply_compression': True,
                'eq_low_gain': 0.6,
                'eq_mid_gain': 1.8,
                'eq_high_gain': 2.0,
                'compression_ratio': 5.0,
                'compression_threshold': 0.15,
                'noise_reduction_strength': 0.2,
            }
        }
        
        return presets

def enhance_audio_file(input_file, output_file, preset='speech_optimized'):
    """
    Convenience function to enhance a single audio file
    
    Args:
        input_file (str): Path to input audio file
        output_file (str): Path to output enhanced audio file
        preset (str): Enhancement preset to use
    """
    enhancer = AudioEnhancer()
    presets = enhancer.create_enhancement_presets()
    
    if preset in presets:
        settings = presets[preset]
    else:
        settings = enhancer.get_default_settings()
    
    return enhancer.enhance_audio(input_file, output_file, settings)

if __name__ == "__main__":
    # Test the audio enhancer
    enhancer = AudioEnhancer()
    presets = enhancer.create_enhancement_presets()
    
    print("Available enhancement presets:")
    for preset_name in presets.keys():
        print(f"  - {preset_name}")
    
    print("\nDefault settings:")
    default_settings = enhancer.get_default_settings()
    for key, value in default_settings.items():
        print(f"  {key}: {value}")
