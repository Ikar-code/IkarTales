"""Test 1 : combien d'images FLUX.1 schnell passe-t-on gratuitement par jour sur Cloudflare Workers AI ?

Variables d'environnement :
  CF_ACCOUNT_ID, CF_API_TOKEN  (obligatoires, jeton avec la permission Workers AI)
  NB_IMAGES  (défaut 20)
  STEPS      (défaut 4, maximum 8 pour flux-1-schnell)

Sortie : out/images/*.jpg et out/images_rapport.json
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

ACCOUNT_ID = os.environ.get("CF_ACCOUNT_ID", "")
API_TOKEN = os.environ.get("CF_API_TOKEN", "")
NB_IMAGES = int(os.environ.get("NB_IMAGES", "20"))
STEPS = int(os.environ.get("STEPS", "4"))
MODEL = "@cf/black-forest-labs/flux-1-schnell"

# Prompts génériques (aucun personnage ni nom d'œuvre) : on teste le quota, pas le contenu.
PROMPTS = [
    "manhwa panel, teenage boy with spiky black hair standing in a school courtyard, glowing blue holographic status window floating in front of him, vertical webtoon style, clean line art",
    "manhwa panel, dramatic close-up of a young fighter's eyes lit by red light, speed lines, dark background, vertical webtoon style",
    "manhwa panel, two rivals facing each other in a huge stadium at sunset, tense atmosphere, vertical webtoon style",
    "manhwa panel, hero training alone in a dim gym at night, sweat, determined expression, vertical webtoon style",
    "manhwa panel, mysterious teacher in a black scarf watching students from a balcony, vertical webtoon style",
]


def generer(prompt: str) -> bytes:
    url = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/{MODEL}"
    corps = json.dumps({"prompt": prompt, "steps": STEPS}).encode()
    requete = urllib.request.Request(
        url,
        data=corps,
        headers={
            "Authorization": f"Bearer {API_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        donnees = json.loads(reponse.read())
    if not donnees.get("success"):
        raise RuntimeError(f"Réponse sans succès : {donnees.get('errors')}")
    return base64.b64decode(donnees["result"]["image"])


def main() -> int:
    if not ACCOUNT_ID or not API_TOKEN:
        print("CF_ACCOUNT_ID et CF_API_TOKEN doivent être définis (secrets GitHub).")
        return 2

    os.makedirs("out/images", exist_ok=True)
    rapport = {"modele": MODEL, "steps": STEPS, "demandees": NB_IMAGES, "reussies": 0, "echecs": [], "images": []}
    debut = time.time()

    for i in range(NB_IMAGES):
        prompt = PROMPTS[i % len(PROMPTS)]
        t0 = time.time()
        try:
            image = generer(prompt)
        except urllib.error.HTTPError as erreur:
            detail = erreur.read().decode(errors="replace")[:300]
            print(f"[{i + 1}/{NB_IMAGES}] HTTP {erreur.code} : {detail}")
            rapport["echecs"].append({"index": i + 1, "code": erreur.code, "detail": detail})
            if erreur.code == 429 or "limit" in detail.lower():
                print("Limite atteinte : arrêt du test.")
                break
            continue
        except Exception as erreur:  # noqa: BLE001
            print(f"[{i + 1}/{NB_IMAGES}] Erreur : {erreur}")
            rapport["echecs"].append({"index": i + 1, "detail": str(erreur)})
            continue

        chemin = f"out/images/image_{i + 1:03d}.jpg"
        with open(chemin, "wb") as fichier:
            fichier.write(image)
        duree = round(time.time() - t0, 2)
        rapport["reussies"] += 1
        rapport["images"].append({"fichier": chemin, "octets": len(image), "secondes": duree})
        print(f"[{i + 1}/{NB_IMAGES}] OK, {len(image)} octets, {duree} s")

    rapport["duree_totale_s"] = round(time.time() - debut, 1)
    with open("out/images_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)

    print(f"\nRésultat : {rapport['reussies']} images sur {NB_IMAGES} en {rapport['duree_totale_s']} s.")
    print("Regarde ensuite l'utilisation de neurons dans le tableau de bord Cloudflare (Workers AI) pour calculer le coût réel par image.")
    return 0 if rapport["reussies"] else 1


if __name__ == "__main__":
    sys.exit(main())
