from stt import record_audio, transcribe
from tts import speak
from agent import ask_agent, init

print("=" * 50)
print("   Zaiqa Restaurant — AI Voice Order System")
print("=" * 50)
print("Initializing agent and MCP server...")

init()

print("Ready! Say 'goodbye' to end the call.")
print("Ctrl+C to force quit.\n")

# Opening greeting
opening = ask_agent("Start the call with a warm greeting as Aisha from Zaiqa Restaurant.")
speak(opening)

while True:
    try:
        audio = record_audio()
        user_text = transcribe(audio)

        if not user_text:
            print("(no speech detected, listening again...)")
            continue

        print(f"\n👤 Customer: {user_text}")

        end_keywords = ["goodbye", "bye", "thank you", "shukriya", "khuda hafiz", "that's all", "nothing else"]
        if any(word in user_text.lower() for word in end_keywords):
            farewell = ask_agent("Customer wants to end the call. Give a warm farewell and mention their order ID and delivery time.")
            speak(farewell)
            print("\n✅ Call ended.")
            break

        reply = ask_agent(user_text)
        speak(reply)

    except KeyboardInterrupt:
        print("\n\nCall interrupted.")
        break