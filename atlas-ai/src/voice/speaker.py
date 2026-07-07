import pyttsx3

FRENCH_VOICE_KEYWORDS = ("fr", "french", "hortense", "julie")


def _pick_voice_id(engine):
    for voice in engine.getProperty("voices"):
        text = f"{voice.id} {voice.name}".lower()
        if any(k in text for k in FRENCH_VOICE_KEYWORDS):
            return voice.id
    return None


def create_engine():
    """Crée un moteur pyttsx3 configuré (voix FR si dispo). Utilisé quand on a
    besoin de pouvoir arrêter la lecture en plein milieu (ex: bouton toggle GUI)."""
    engine = pyttsx3.init()
    engine.setProperty("rate", 175)

    voice_id = _pick_voice_id(engine)
    if voice_id:
        engine.setProperty("voice", voice_id)

    return engine


def speak(text: str):
    """Fait parler l'assistant à voix haute (mode simple, non interruptible)."""
    if not text:
        return

    engine = create_engine()
    engine.say(text)
    engine.runAndWait()
    engine.stop()