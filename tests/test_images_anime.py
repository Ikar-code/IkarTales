"""Test 6 : cohérence de style et de personnage en anime avec FLUX.1 schnell (Cloudflare Workers AI).

Le Test 1 a montré que les images sont bonnes une par une mais que chaque prompt donne un style
différent et un héros différent. Ici, chaque image reçoit le même bloc de style et la même fiche de
personnage ; seules la scène et la lumière changent, comme dans une vraie séquence d'histoire.
On regarde ensuite à l'oeil si le héros reste reconnaissable d'une image à l'autre.

Variables d'environnement :
  CF_ACCOUNT_ID, CF_API_TOKEN  (obligatoires, jeton avec la permission Workers AI)
  NB_IMAGES  (défaut 10, maximum utile : 10 scènes, puis la séquence recommence)
  STEPS      (défaut 4, maximum 8 pour flux-1-schnell)

Sortie : out/images_anime/*.jpg et out/images_anime_rapport.json (avec le prompt de chaque image).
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
NB_IMAGES = int(os.environ.get("NB_IMAGES", "10"))
STEPS = int(os.environ.get("STEPS", "4"))
MODEL = "@cf/black-forest-labs/flux-1-schnell"

# Bloc de style : identique dans toutes les images. Aucun nom de série ni de studio.
STYLE = (
    "anime screenshot, modern anime style, clean cel shading, soft gradients, "
    "crisp line art, detailed expressive eyes, cinematic framing"
)

# Fiche du héros : identique dans toutes les images.
HEROS = (
    "main character: 16 year old boy, short spiky black hair, large dark eyes, slim build, "
    "small white scar across his left eyebrow, navy blue school blazer over a white shirt with a red tie"
)

# Séquence de scènes : seule la scène et la lumière changent.
SCENES = [
    "standing in a bright school hallway at morning, staring at a ranking board where his name is last, "
    "soft daylight, discouraged expression",
    "alone on a school rooftop at dusk, warm orange light, a tiny spark of light on his fingertips, sad smile",
    "sitting on his bed in a dim dormitory room at night, a glowing blue holographic status window floating "
    "in front of him, cold blue light, surprised expression",
    "extreme close-up of his face, the blue holographic window reflected in his eyes, dark background, "
    "wide eyes full of disbelief",
    "training alone in a dim gym at night, sweat on his face, a single overhead lamp, determined expression, "
    "no blazer, white shirt only",
    "sitting at his desk in a bright classroom while blurred classmates laugh behind him, flat daylight, "
    "looking down, clenched fists",
    "facing a tall rival boy with spiky orange hair in a school courtyard at sunset, warm golden light, "
    "tense atmosphere, both glaring at each other",
    "unleashing a powerful surge of blue energy around his fists, strong contrast, dramatic low angle, "
    "energy particles in the air, fierce expression",
    "a mysterious teacher in a black scarf watches him from a balcony above, cool evening light, "
    "he looks up toward the balcony, serious expression",
    "walking forward on a school road at dawn, soft pink and gold sky, wind in his hair, confident smile",
]


def construire_prompt(scene: str) -> str:
    prompt = f"{STYLE}. {HEROS}. Scene: {scene}."
    if len(prompt) > 2000:
        raise ValueError(f"Prompt trop long ({len(prompt)} caractères) : maximum 2048 pour flux-1-schnell")
    return prompt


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

    os.makedirs("out/images_anime", exist_ok=True)
    rapport = {
        "modele": MODEL,
        "steps": STEPS,
        "demandees": NB_IMAGES,
        "style": STYLE,
        "heros": HEROS,
        "reussies": 0,
        "echecs": [],
        "images": [],
    }
    debut = time.time()

    for i in range(NB_IMAGES):
        prompt = construire_prompt(SCENES[i % len(SCENES)])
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

        chemin = f"out/images_anime/scene_{i + 1:02d}.jpg"
        with open(chemin, "wb") as fichier:
            fichier.write(image)
        duree = round(time.time() - t0, 2)
        rapport["reussies"] += 1
        rapport["images"].append({"fichier": chemin, "octets": len(image), "secondes": duree, "prompt": prompt})
        print(f"[{i + 1}/{NB_IMAGES}] OK, {len(image)} octets, {duree} s")

    rapport["duree_totale_s"] = round(time.time() - debut, 1)
    with open("out/images_anime_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)

    print(f"\nRésultat : {rapport['reussies']} images sur {NB_IMAGES} en {rapport['duree_totale_s']} s.")
    print("Ouvre les images dans l'ordre : le héros est-il reconnaissable d'une scène à l'autre ?")
    return 0 if rapport["reussies"] else 1


if __name__ == "__main__":
    sys.exit(main())
