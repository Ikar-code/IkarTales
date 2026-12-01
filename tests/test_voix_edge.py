"""Test 5 : voix Edge TTS (gratuite, sans clé, non officielle) en français depuis un runner GitHub.

On vérifie trois choses : le service répond depuis GitHub Actions (pas de blocage), la vitesse,
et la qualité à l'écoute. Chaque paragraphe est une requête séparée pour voir aussi si une série
d'appels est bloquée.

Variables d'environnement :
  VOIX         une ou plusieurs voix séparées par des virgules (défaut fr-FR-HenriNeural,fr-FR-DeniseNeural)
  REPETITIONS  nombre de paragraphes (défaut 20, environ 10 minutes d'audio)
  VITESSE      réglage de vitesse d'Edge TTS (défaut +0%)

Sortie : out/edge/<voix>.mp3 et out/edge_rapport.json
"""
import asyncio
import json
import os
import subprocess
import sys
import time

import edge_tts

VOIX = [v.strip() for v in os.environ.get("VOIX", "fr-FR-HenriNeural,fr-FR-DeniseNeural").split(",") if v.strip()]
REPETITIONS = int(os.environ.get("REPETITIONS", "20"))
VITESSE = os.environ.get("VITESSE", "+0%")

PARAGRAPHE = (
    "Je m'appelle Daiki, et le jour où l'école m'a classé dernier, j'ai cru que ma vie venait de s'arrêter. "
    "Mon pouvoir était minuscule, presque ridicule : une simple étincelle au bout des doigts. "
    "Pourtant, une fenêtre bleue est apparue devant mes yeux, et elle m'a chuchoté une promesse : "
    "chaque limite que je brise deviendra de la puissance. "
    "Je ne savais pas encore que cette promesse allait me coûter bien plus que du sommeil. "
    "Mais ce soir-là, dans le silence du dortoir, j'ai décidé de ne plus jamais reculer."
)


async def synthetiser(texte: str, voix: str) -> tuple[bytes, dict]:
    """Une requête Edge TTS. Retourne l'audio et le nombre de repères de temps reçus par type."""
    try:
        communication = edge_tts.Communicate(texte, voix, rate=VITESSE, boundary="WordBoundary")
    except TypeError:  # anciennes versions sans le paramètre boundary
        communication = edge_tts.Communicate(texte, voix, rate=VITESSE)

    audio = bytearray()
    reperes: dict[str, int] = {}
    async for morceau in communication.stream():
        if morceau["type"] == "audio":
            audio.extend(morceau["data"])
        else:
            reperes[morceau["type"]] = reperes.get(morceau["type"], 0) + 1
    if not audio:
        raise RuntimeError("Aucun audio reçu")
    return bytes(audio), reperes


def duree_mp3(chemin: str) -> float:
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", chemin],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(sortie.stdout.strip())


async def tester_voix(voix: str) -> dict:
    os.makedirs("out/edge", exist_ok=True)
    chemin = f"out/edge/{voix}.mp3"
    rapport = {"voix": voix, "paragraphes_demandes": REPETITIONS, "reussis": 0, "erreurs": [], "reperes": {}}
    debut = time.time()

    with open(chemin, "wb") as fichier:
        for i in range(REPETITIONS):
            for tentative in range(1, 4):
                try:
                    audio, reperes = await synthetiser(PARAGRAPHE, voix)
                except Exception as erreur:  # noqa: BLE001
                    message = f"paragraphe {i + 1}, tentative {tentative} : {type(erreur).__name__} {str(erreur)[:200]}"
                    print(message)
                    rapport["erreurs"].append(message)
                    await asyncio.sleep(3 * tentative)
                    continue
                fichier.write(audio)
                rapport["reussis"] += 1
                for type_repere, nombre in reperes.items():
                    rapport["reperes"][type_repere] = rapport["reperes"].get(type_repere, 0) + nombre
                break

    rapport["duree_calcul_s"] = round(time.time() - debut, 1)
    if rapport["reussis"]:
        try:
            rapport["duree_audio_s"] = round(duree_mp3(chemin), 1)
            rapport["rtf"] = round(rapport["duree_calcul_s"] / rapport["duree_audio_s"], 3)
            rapport["estimation_calcul_pour_1h_audio_min"] = round(rapport["rtf"] * 60, 1)
        except Exception as erreur:  # noqa: BLE001
            rapport["erreurs"].append(f"ffprobe : {erreur}")
    return rapport


async def main() -> int:
    voix_francaises = []
    try:
        toutes = await edge_tts.list_voices()
        voix_francaises = sorted(v["ShortName"] for v in toutes if v["Locale"].startswith("fr-"))
    except Exception as erreur:  # noqa: BLE001
        print(f"Liste des voix indisponible : {erreur}")

    resultats = {"voix_francaises_disponibles": voix_francaises, "tests": []}
    for voix in VOIX:
        print(f"--- {voix} ---")
        resultats["tests"].append(await tester_voix(voix))

    os.makedirs("out", exist_ok=True)
    with open("out/edge_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(resultats, fichier, ensure_ascii=False, indent=2)
    print(json.dumps(resultats, ensure_ascii=False, indent=2))

    return 0 if any(t["reussis"] for t in resultats["tests"]) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
