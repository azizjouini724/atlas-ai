import pyttsx3

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = pyttsx3.init()
        _engine.setProperty("rate", 175)  # vitesse de parole

        # essaie de sélectionner une voix française si dispo
        for voice in _engine.getProperty("voices"):
            if "fr" in voice.id.lower() or "french" in voice.name.lower():
                _engine.setProperty("voice", voice.id)
                break

    return _engine


def speak(text: str):
    """Fait parler l'assistant à voix haute."""
    if not text:
        return
    engine = _get_engine()
    engine.say(text)
    engine.runAndWait()