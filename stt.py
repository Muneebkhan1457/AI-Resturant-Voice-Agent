import sounddevice as sd
import soundfile as sf
from faster_whisper import WhisperModel
import numpy as np

SAMPLE_RATE = 16000
SILENCE_THRESHOLD = 0.01
SILENCE_DURATION = 2.0  # seconds of silence to stop recording
MAX_DURATION = 30  # max seconds to record

whisper_model = WhisperModel("small", compute_type="int8")

def record_audio():
    print("\n🎤 Listening... (speak freely, auto-stops on silence)")
    
    buffer = []
    silent_chunks = 0
    speaking_started = False
    chunk_size = int(SAMPLE_RATE * 0.1)  # 100ms chunks
    max_chunks = int(MAX_DURATION / 0.1)
    silence_chunks_needed = int(SILENCE_DURATION / 0.1)

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32") as stream:
        for _ in range(max_chunks):
            chunk, _ = stream.read(chunk_size)
            buffer.append(chunk.copy())
            volume = np.abs(chunk).mean()

            if volume > SILENCE_THRESHOLD:
                speaking_started = True
                silent_chunks = 0
            elif speaking_started:
                silent_chunks += 1
                if silent_chunks >= silence_chunks_needed:
                    print("✅ Done listening.")
                    break

    return np.concatenate(buffer).flatten()

def transcribe(audio_np):
    sf.write("temp.wav", audio_np, SAMPLE_RATE)
    segments, _ = whisper_model.transcribe("temp.wav")
    text = "".join([s.text for s in segments]).strip()
    return text