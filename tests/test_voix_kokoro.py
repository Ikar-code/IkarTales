"""Test 2 : vitesse et qualité de la voix Kokoro sur le CPU d'un runner GitHub, en français.

Variables d'environnement :
  VOIX       (défaut ff_siwis, la voix française de Kokoro)
  LANG_CODE  (défaut f = français)
  REPETITIONS  nombre de fois où le texte est répété pour simuler un texte plus long (défaut 3)

Sortie : out/voix.wav et out/voix_rapport.json
"""
import json
import os
import sys
import time

import numpy as np
import soundfile as sf
from kokoro import KPipeline

VOIX = os.environ.get("VOIX", "ff_siwis")
LANG_CODE = os.environ.get("LANG_CODE", "f")
REPETITIONS = int(os.environ.get("REPETITIONS", "3"))
FREQUENCE = 24000

TEXTE = (
    "Je m'appelle Daiki, et le jour où l'école m'a classé dernier, j'ai cru que ma vie venait de s'arrêter. "
    "Mon pouvoir était minuscule, presque ridicule : une simple étincelle au bout des doigts. "
    "Pourtant, une fenêtre bleue est apparue devant mes yeux, et elle m'a chuchoté une promesse : "
    "chaque limite que je brise deviendra de la puissance. "
    "Je ne savais pas encore que cette promesse allait me coûter bien plus que du sommeil. "
    "Mais ce soir-là, dans le silence du dortoir, j'ai décidé de ne plus jamais reculer."
)


def main() -> int:
    pipeline = KPipeline(lang_code=LANG_CODE)
    texte = "\n".join([TEXTE] * REPETITIONS)

    morceaux = []
    debut = time.time()
    for _, _, audio in pipeline(texte, voice=VOIX, speed=1.0, split_pattern=r"\n+"):
        morceaux.append(audio.numpy() if hasattr(audio, "numpy") else np.asarray(audio))
    duree_calcul = time.time() - debut

    if not morceaux:
        print("Aucun audio généré.")
        return 1

    audio_complet = np.concatenate(morceaux)
    duree_audio = len(audio_complet) / FREQUENCE
    rtf = duree_calcul / duree_audio

    os.makedirs("out", exist_ok=True)
    sf.write("out/voix.wav", audio_complet, FREQUENCE)

    rapport = {
        "voix": VOIX,
        "langue": LANG_CODE,
        "caracteres": len(texte),
        "duree_audio_s": round(duree_audio, 1),
        "duree_calcul_s": round(duree_calcul, 1),
        "rtf": round(rtf, 3),
        "estimation_calcul_pour_1h_audio_min": round(rtf * 60, 1),
        "estimation_calcul_pour_3h_audio_min": round(rtf * 180, 1),
    }
    with open("out/voix_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)

    print(json.dumps(rapport, ensure_ascii=False, indent=2))
    print("\nÉcoute out/voix.wav (artefact du workflow) pour juger la qualité en français.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
