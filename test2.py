from sesame_companion import SesameCompanionApp, VoiceInterface
v = VoiceInterface(voice_enabled=True, gemini_api_key="mock")
v.speak("testing eleven labs", async_mode=False)
