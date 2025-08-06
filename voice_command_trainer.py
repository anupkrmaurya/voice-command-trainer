import streamlit as st
import re
import speech_recognition as sr
from pydub import AudioSegment
import tempfile
import os

FILLER_WORDS = [
    "please", "hey", "can you", "would you", "could you", "robot", "bot", "the", "a"
]
MOVE_COMMANDS = {
    "forward": (0, 1), "up": (0, 1),
    "back": (0, -1), "backward": (0, -1),
    "left": (-1, 0),
    "right": (1, 0)
}
GRID_SIZE = 5

def clean_text(text):
    text = text.lower()
    for word in FILLER_WORDS:
        text = re.sub(r'\b' + re.escape(word) + r'\b', '', text)
    return ' '.join(text.split())

def match_intent(cleaned):
    intent = "UNKNOWN"
    direction = None
    for word in MOVE_COMMANDS:
        if word in cleaned:
            intent = "MOVE"
            direction = word.upper()
            return intent, direction
    if "stop" in cleaned or "halt" in cleaned:
        intent = "STOP"
        direction = "-"
    return intent, direction

def draw_grid(x, y, size=5):
    grid = [["⬜" for _ in range(size)] for _ in range(size)]
    grid[size-1-y][x] = "🤖"  # (0,0) at bottom-left
    grid_str = "\n".join("".join(row) for row in grid)
    return grid_str

if "robot_x" not in st.session_state:
    st.session_state.robot_x = GRID_SIZE // 2
if "robot_y" not in st.session_state:
    st.session_state.robot_y = GRID_SIZE // 2

st.title("🔵 Voice Command Trainer")
st.write(
    "Speak or type a command for the robot (e.g., 'Hey robot, go left!')."
)

# --- Voice input section ---
st.subheader("🎤 Record and use your voice!")
audio_file = st.audio_input("Record a quick command and click Stop/Done.")

mic_text = ""
if audio_file:
    # Save temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tfile:
        tfile.write(audio_file.read())
        temp_wav = tfile.name

    # Make sure format is correct for recognizer
    try:
        sound = AudioSegment.from_file(temp_wav)
        sound = sound.set_channels(1).set_frame_rate(16000)
        reconv_path = temp_wav.replace(".wav", "_16k.wav")
        sound.export(reconv_path, format="wav")
        r = sr.Recognizer()
        with sr.AudioFile(reconv_path) as source:
            audio = r.record(source)
            try:
                mic_text = r.recognize_google(audio)
                st.success(f"Recognized Text: {mic_text}")
            except sr.UnknownValueError:
                st.error("Sorry, the audio could not be recognized. Try again.")
                mic_text = ""
            except Exception as e:
                st.error(f"Transcription error: {str(e)}")
                mic_text = ""
        os.remove(reconv_path)
    except Exception as e:
        st.error(f"Audio conversion error: {str(e)}")
    os.remove(temp_wav)

# --- Text input section ---
with st.form("command_form"):
    user_command = st.text_input(
        "Or type your 'voice' command below:",
        placeholder="e.g. Hey robot, go right please!"
    )
    submitted = st.form_submit_button("Send Command")

# --- Process input (voice first if present) ---
final_command = mic_text.strip() if mic_text else user_command.strip()

if (mic_text or (submitted and user_command.strip())) and final_command:
    st.header("🗣️ Command Received")
    st.write(f"`{final_command}`")

    # Step 1: Clean
    cleaned = clean_text(final_command)
    st.header("🔍 Cleaned Command")
    st.code(cleaned)

    # Step 2: Intent
    intent, direction = match_intent(cleaned)
    st.header("🧠 Intent Detection")
    if intent == "MOVE":
        st.success(f"Intent: MOVE  |  Direction: {direction}")
    elif intent == "STOP":
        st.warning("Intent: STOP/HALT")
    else:
        st.error("Intent: UNKNOWN - Try saying or typing 'go left', 'move forward', etc.")

    # Step 3: Move logic
    x, y = st.session_state.robot_x, st.session_state.robot_y
    old_x, old_y = x, y
    if intent == "MOVE" and direction and direction.lower() in MOVE_COMMANDS:
        dx, dy = MOVE_COMMANDS[direction.lower()]
        x = max(0, min(GRID_SIZE-1, x+dx))
        y = max(0, min(GRID_SIZE-1, y+dy))
        st.session_state.robot_x = x
        st.session_state.robot_y = y
        st.balloons()
        st.info(f"🤖 Robot moved from ({old_x},{old_y}) to ({x},{y})")
    elif intent == "STOP":
        st.info("🤖 Robot stays at current position.")
    elif intent == "UNKNOWN":
        st.info("🤖 Robot didn't understand and stays put.")

# --- Always show grid ---
st.header("🕹️ Robot World")
st.code(draw_grid(st.session_state.robot_x, st.session_state.robot_y, GRID_SIZE), language="markdown")
