from src.core.llm_client import ask_llm
from src.voice.listener import listen_once
from src.voice.speaker import speak
from src.memory.db import (
    init_db,
    list_conversations,
    get_or_create_conversation,
    save_message,
    load_history,
)
from src.files.reader import extract_file_content


def choose_conversation() -> tuple[int, list[dict], str]:
    existing = list_conversations()

    if existing:
        print("Discussions existantes :")
        for i, name in enumerate(existing, start=1):
            print(f"  [{i}] {name}")
        print()
        print("Tape un numéro pour reprendre une discussion, ou un nouveau nom pour en créer une.\n")

    choice = input("Discussion : ").strip()
    while not choice:
        choice = input("Merci de donner un nom ou un numéro : ").strip()

    # si l'utilisateur tape un numéro valide, on récupère le nom correspondant
    if choice.isdigit() and existing:
        index = int(choice) - 1
        if 0 <= index < len(existing):
            name = existing[index]
        else:
            print("Numéro invalide, nouvelle discussion créée avec ce nom à la place.")
            name = choice
    else:
        name = choice

    conv_id = get_or_create_conversation(name)
    history = load_history(conv_id)

    if history:
        print(f"\n📂 Discussion '{name}' reprise ({len(history)} messages).\n")
        print("--- Historique ---")
        for msg in history:
            speaker_label = "Toi" if msg["role"] == "user" else "Atlas"
            print(f"{speaker_label} : {msg['content']}")
        print("--- Fin historique ---\n")
    else:
        print(f"\n🆕 Nouvelle discussion '{name}' créée.\n")

    return conv_id, history, name


def main():
    init_db()

    print("=== Atlas AI (semaine 3 - historique) ===")
    print("Écris ton message normalement.")
    print("Pour parler au micro, tape le mot : micro")
    print("Tape 'quit' pour quitter.\n")

    conv_id, history, current_name = choose_conversation()

    voice_output = True  # lecture à voix haute activée par défaut

    while True:
        typed = input("Toi : ").strip()

        if typed.lower() == "voix":
            voice_output = not voice_output
            status = "activée 🔊" if voice_output else "désactivée 🔇"
            print(f"Lecture à voix haute {status}.\n")
            continue

        if typed.lower() == "fichier":
            file_path = input("Chemin du fichier : ").strip().strip('"')
            print("📄 Lecture du fichier en cours...")
            content = extract_file_content(file_path)

            if content.startswith("[Erreur"):
                print(content)
                continue

            context_message = (
                f"Voici le contenu du fichier '{file_path}' que l'utilisateur vient "
                f"de partager :\n\n{content}\n\n"
                "Tu peux répondre à ses questions à ce sujet."
            )

            history.append({"role": "user", "content": context_message})
            history.append({
                "role": "assistant",
                "content": "J'ai bien lu le fichier, pose-moi tes questions dessus.",
            })

            save_message(conv_id, "user", context_message)
            save_message(conv_id, "assistant", "J'ai bien lu le fichier, pose-moi tes questions dessus.")

            print("✅ Fichier chargé. Tu peux poser tes questions dessus.\n")
            continue

        if typed.lower() == "liste":
            names = list_conversations()
            print("\nDiscussions existantes :")
            for i, name in enumerate(names, start=1):
                marker = " (en cours)" if name == current_name else ""
                print(f"  [{i}] {name}{marker}")
            print()
            continue

        if typed.lower() == "micro":
            user_input = listen_once()
            print(f"Toi (voix) : {user_input}")
        else:
            user_input = typed

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q", "stop", "quitte"):
            speak("À bientôt !")
            print("À bientôt !")
            break

        response = ask_llm(user_input, history)
        print(f"Atlas : {response}\n")
        if voice_output:
            speak(response)

        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": response})

        save_message(conv_id, "user", user_input)
        save_message(conv_id, "assistant", response)


if __name__ == "__main__":
    main()