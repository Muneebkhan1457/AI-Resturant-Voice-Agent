import sounddevice as sd
import numpy as np
from kokoro import KPipeline

kokoro = KPipeline(lang_code="a")

def speak(text):
    print(f"\n🤖 Aisha: {text}")
    if not text or not text.strip():
        return

    generator = kokoro(text, voice="af_heart")
    
    for _, _, audio in generator:
        if audio is not None and len(audio) > 0:
            sd.play(audio, samplerate=24000)
            sd.wait()