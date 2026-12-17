# Atlas AI

Assistant IA de bureau qui fonctionne **en local** : le modèle de langage, la reconnaissance vocale et l'historique restent sur ta machine.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-000000?logo=ollama&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

## Fonctionnalités

- **Chat avec un LLM local** (`qwen2.5:3b` via Ollama), en français.
- **Interface graphique** CustomTkinter et **mode console**.
- **Commande vocale** hors ligne avec Vosk.
- **Lecture à voix haute** des réponses avec pyttsx3.
- **Analyse de fichiers** : PDF, Word (`.docx`), Excel (`.xlsx`, `.xlsm`) et images (modèle `moondream`).
- **Discussions sauvegardées** dans SQLite : création, reprise et suppression (suppression depuis l'interface graphique).

## Stack technique

| Domaine | Outils |
|---|---|
| Langage | Python |
| Modèles | Ollama (`qwen2.5:3b`, `moondream`) |
| Interface | CustomTkinter |
| Voix | Vosk, sounddevice, pyttsx3 |
| Fichiers | pdfplumber, python-docx, openpyxl |
| Stockage | SQLite |

## Structure

```
atlas-ai/
├── main.py          # mode console
├── main_gui.py      # interface graphique
├── requirements.txt
└── src/
    ├── core/        # client Ollama
    ├── voice/       # écoute et synthèse vocale
    ├── files/       # lecture des documents et images
    ├── memory/      # historique SQLite
    └── gui/         # application CustomTkinter
```

## Installation

Prérequis : Python 3.10 ou plus et [Ollama](https://ollama.com).

```bash
git clone https://github.com/azizjouini724/atlas-ai.git
cd atlas-ai/atlas-ai

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

pip install -r requirements.txt
ollama pull qwen2.5:3b
ollama pull moondream
mkdir data
```

Pour la voix, télécharge le modèle `vosk-model-small-fr-0.22` depuis le [site de Vosk](https://alphacephei.com/vosk/models), puis décompresse-le dans le dossier `models/`.

## Utilisation

Vérifie qu'Ollama est lancé, puis depuis le dossier `atlas-ai/` :

```bash
python main_gui.py   # interface graphique
python main.py       # mode console
```

Commandes du mode console :

| Commande | Effet |
|---|---|
| `micro` | parler au lieu d'écrire |
| `fichier` | charger un document ou une image |
| `voix` | activer ou couper la lecture vocale |
| `liste` | afficher les discussions |
| `quit` | quitter |

## Limites actuelles

- Le contenu d'un fichier est limité à 8 000 caractères.
- Les réponses s'affichent en une fois, sans streaming.

## Feuille de route

- Recherche dans de longs documents (RAG).
- Exécution de commandes.

## Auteur

**Mohamed Aziz Jouini** · [GitHub](https://github.com/azizjouini724) · [LinkedIn](https://www.linkedin.com/in/mohamed-aziz-jouini-650815361/) · [Portfolio](https://mohamedazizjouini.me)
