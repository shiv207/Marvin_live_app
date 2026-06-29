# Marvin Companion App

AI-powered natural language interface for Marvin, a small robot companion controlled with Google Gemini, speech input, and local text-to-speech.

Marvin is built on top of the Sesame robot platform and the original companion-app codebase. This repository adapts that work for a Marvin-themed desktop companion experience.

## Setup

### Requirements

- Python 3.7+
- Marvin/Sesame-compatible robot on the same network
- Google Gemini API key from [ai.google.dev](https://aistudio.google.com/app/apikey)

### Installation

```powershell
pip install -r requirements.txt
```

### Configuration

Option 1 - Environment variables:

```powershell
# To test without the robot you can set SESAME_ROBOT_IP to 'mock'
$env:SESAME_ROBOT_IP="192.168.1.100"
$env:GEMINI_API_KEY="your_key_here"
```

Option 2 - `.env` file:

```
SESAME_ROBOT_IP=192.168.1.100
GEMINI_API_KEY=your_key_here
VOICE_ENABLED=true
TTS_ENGINE=pyttsx3
WAKE_WORD=hey sesame
WAKE_WORD_MODE=false
```

## Usage

### CLI Mode

```powershell
python sesame_companion.py
```

### GUI Mode

```powershell
python sesame_gui.py
```

## Features

### Commands

- **Movement**: walk, dance, wave, swim, pushup, bow, shake, etc.
- **Control**: idle, stop, rest
- **Status**: Check robot state

### Faces

- **Conversational**: happy, sad, angry, excited, sleepy, love, confused, surprised
- **Action-specific**: Auto-selected during movements

### Voice Control

- Speech recognition via Google Speech API
- TTS engines: pyttsx3/local macOS `say` or Gemini
- Wake word support: "hey sesame" (configurable)
- Audio-synced talking animation

### AI Personality

- Small robot with limited intelligence
- Randomly sarcastic/mean responses (~90%)
- Self-aware of being artificial (~20%)
- Short, simple responses with comedic timing

### Experimental Prompts

When you have hardware this fun to play around with, why not play around with the prompt too?

The new prompt presets give Marvin a couple of deliberately chaotic personalities:

- **Bihari persona**: Makes Marvin speak with a Bihari/Bhojpuri-flavoured style, regional slang, and plenty of swearing.
- **Drunkard persona**: Makes Marvin talk and behave like a drunk man on the street, complete with slurred, unpredictable, and rowdy responses.

These prompts are meant for experimentation and comedy. They contain strong language and may generate offensive responses, so use them with that expectation—and have fun with it.

## Architecture

### Components

**VoiceInterface**

- Speech recognition (Google Speech API)
- TTS with pyttsx3, macOS `say`, or Gemini
- Audio-level based mouth animation (pyaudio)
- Wake word detection

**SesameRobotController**

- HTTP API client for robot control
- Handles face-only updates (idle command)
- Command validation and error handling

**GeminiInterface**

- Natural language processing
- Command/face extraction from user input
- Personality and response generation

**SesameCompanionApp**

- Orchestrates all components
- Interactive CLI loop
- Command routing and execution

### Face Animation System

The robot has two types of faces:

- **Base faces**: Emotion with mouth closed (e.g., `happy`)
- **Talk variants**: Same emotion with mouth open (e.g., `talk_happy`)

During TTS, the system switches between base and talk variants based on audio levels detected via pyaudio. Falls back to time-based animation if audio monitoring unavailable.

### API Protocol

**Command endpoint**: `POST /api/command`

```json
{"command": "walk"}
{"face": "happy"}
{"command": "wave", "face": "excited"}
```

**Status endpoint**: `GET /api/status`

```json
{
  "currentCommand": "idle",
  "currentFace": "happy",
  "networkConnected": true
}
```

## Sources And Credits

- Robot platform: Marvin uses the Sesame robot hardware/API design as its base.
- Original code: This project started from the Sesame companion-app codebase and has been adapted for Marvin.
- AI: Gemini API from Google AI Studio powers command interpretation and optional natural TTS.
- Speech: SpeechRecognition is used for voice input, and pyttsx3/macOS `say` is used for local TTS.

If publishing publicly, replace this section with the exact upstream robot and original-code repository links so attribution is precise.

## Finding Robot IP

1. Connect robot via USB
2. Open serial monitor at 115200 baud
3. Look for: `Connected to network! IP: X.X.X.X`

## Troubleshooting

**pyaudio not available**

- Audio-synced animation will fall back to time-based
- Install: `pip install pyaudio`
- Windows: May need unofficial wheel from [here](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio)

**Robot connection failed**

- Verify robot is on and connected to network
- Check IP address is correct
- Ensure same network/subnet
- Test with `curl http://ROBOT_IP/api/status`

**TTS not working**

- pyttsx3/local macOS `say`: Check system TTS engines installed
- Gemini TTS: Requires valid API key and `pygame` package

**Wake word not detecting**

- Adjust microphone input level
- Reduce ambient noise
- Speak clearly near microphone
