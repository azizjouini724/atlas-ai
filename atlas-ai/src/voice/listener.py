import json
import queue
import sounddevice as sd
from vosk import Model, KaldiRecognizer

MODEL_PATH = "models/vosk-model-small-fr-0.22"
SAMPLE_RATE = 16000

_model = None
_audio_queue = queue.Queue()


def _load_model():
    global _model
    if _model is None:
        _model = Model(MODEL_PATH)
    return _model


def _audio_callback(indata, frames, time_info, status):
    if status:
        print(f"[Vosk] statut audio : {status}")
    _audio_queue.put(bytes(indata))


def listen_once(timeout_seconds: int = 8) -> str:
    """
    Écoute le micro et retourne le texte reconnu dès qu'une phrase complète
    est détectée (silence après parole), ou une chaîne vide si rien compris.
    """
    model = _load_model()
    recognizer = KaldiRecognizer(model, SAMPLE_RATE)

    with sd.RawInputStream(
        samplerate=SAMPLE_RATE,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=_audio_callback,
    ):
        print("🎤 Je t'écoute...")
        import time
        start = time.time()

        while time.time() - start < timeout_seconds:
            data = _audio_queue.get()
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                text = result.get("text", "").strip()
                if text:
                    return text

        # timeout atteint, on récupère ce qu'on a partiellement compris
        partial = json.loads(recognizer.FinalResult())
        return partial.get("text", "").strip()