import urllib.request
import json

# API Configuration
API_KEY = "sk_18d1b334128da9bcb2efc17ff60c6d8347ed7fb702856c71"
# The voice ID you requested:
VOICE_ID = "SOYHLrjzK2X1ezoPC6cr"
URL = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"

headers = {
    "Accept": "audio/mpeg",
    "Content-Type": "application/json",
    "xi-api-key": API_KEY
}

# The text and settings for the TTS
data = {
    "text": "Hello! This is a simple test of the ElevenLabs Text-to-Speech API. I hope it sounds great.",
    "model_id": "eleven_multilingual_v2",
    "voice_settings": {
        "stability": 0.5,
        "similarity_boost": 0.5
    }
}

print(f"Sending request to ElevenLabs API for voice ID: {VOICE_ID}...")

# Prepare the POST request
req = urllib.request.Request(URL, data=json.dumps(data).encode('utf-8'), headers=headers, method='POST')

try:
    with urllib.request.urlopen(req) as response:
        if response.status == 200:
            output_filename = "output.mp3"
            with open(output_filename, 'wb') as f:
                f.write(response.read())
            print(f"Success! Audio saved to {output_filename}")
        else:
            print(f"Failed with status code: {response.status}")
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code}")
    print("Error details:", e.read().decode('utf-8'))
except urllib.error.URLError as e:
    print(f"URL Error: {e.reason}")
