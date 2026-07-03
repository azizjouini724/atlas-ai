import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"  # change ici si tu utilises un autre modèle

SYSTEM_PROMPT = (
    "Tu es Atlas, un assistant vocal intelligent qui fonctionne entièrement en local. "
    "Tu réponds de façon claire, concise et utile en français."
)


def ask_llm(user_message: str, history: list | None = None) -> str:
    """
    Envoie un message au LLM local via Ollama et retourne la réponse texte.

    history : liste optionnelle de messages précédents au format
              [{"role": "user"/"assistant", "content": "..."}]
    """
    if history is None:
        history = []

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=60)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        return "Erreur : impossible de contacter Ollama. Vérifie qu'il tourne bien (`ollama serve`)."
    except requests.exceptions.Timeout:
        return "Erreur : le modèle a mis trop de temps à répondre."
    except requests.exceptions.RequestException as e:
        return f"Erreur inattendue : {e}"

    data = response.json()
    return data["message"]["content"]