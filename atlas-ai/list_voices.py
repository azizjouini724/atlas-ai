import sys

print("Etape 1 : import de pyttsx3...", flush=True)

try:
    import pyttsx3
except Exception as e:
    print(f"ERREUR à l'import : {e}", flush=True)
    sys.exit(1)

print("Etape 2 : import OK. Initialisation du moteur...", flush=True)

try:
    engine = pyttsx3.init()
except Exception as e:
    print(f"ERREUR à l'init : {e}", flush=True)
    sys.exit(1)

print("Etape 3 : moteur initialisé. Récupération des voix...", flush=True)

try:
    voices = engine.getProperty("voices")
except Exception as e:
    print(f"ERREUR à la récupération des voix : {e}", flush=True)
    sys.exit(1)

print(f"Etape 4 : {len(voices)} voix trouvée(s).\n", flush=True)

for i, v in enumerate(voices):
    print(f"[{i}] id: {v.id}", flush=True)
    print(f"     name: {v.name}", flush=True)
    print(f"     langs: {v.languages}\n", flush=True)

print("Terminé.", flush=True)