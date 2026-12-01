"""Test 6 : cohérence de style et de personnages en anime avec FLUX.1 schnell (Cloudflare Workers AI).

Le Test 1 a montré que les images sont bonnes une par une mais que chaque prompt donne un style
différent et un héros différent. Ici, chaque image reçoit le même bloc de style et les mêmes fiches
de personnages ; seules la scène et la lumière changent, comme dans une vraie séquence d'histoire.
On regarde ensuite à l'oeil si le héros et le rival restent reconnaissables d'une image à l'autre.

Les fiches décrivent des traits génériques (cheveux, carrure, pilosité) inspirés de photos de
référence. FLUX.1 schnell ne prend que du texte : il ne copie pas un visage, il suit la description.
Aucune photo ni aucun nom de personne réelle n'est dans le dépôt (public).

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
    "anime screenshot, modern shonen anime style, clean cel shading, bold line art, "
    "cinematic lighting, sharp expressive eyes, no blush"
)

# Fiche du héros : identique dans toutes les images.
HEROS = (
    "main character: 17 year old boy, sturdy broad build, short wavy black hair swept to the side, "
    "short stubble beard, warm brown skin, dark brown eyes, thick eyebrows, strong jawline, "
    "navy blue school blazer over a white shirt with a red tie"
)

# Fiche du rival : identique dans les images où il apparaît.
RIVAL = (
    "rival character: 17 year old boy, slim build, voluminous curly black hair, thin mustache, "
    "light brown skin, half-lidded calm eyes, navy blue school blazer with an open collar and no tie"
)

# Séquence de scènes : (scène, le rival apparaît-il ?). Seules la scène et la lumière changent.
SCENES = [
    ("main character standing in a bright school hallway at morning, staring at a ranking board where his name "
     "is last, soft daylight, clenched jaw, hurt but stubborn expression", False),
    ("main character alone on a school rooftop at dusk, warm orange light, a tiny spark of light on his clenched "
     "fist, determined look toward the horizon", False),
    ("main character sitting on his bed in a dim dormitory room at night, a glowing blue holographic status "
     "window floating in front of him, cold blue light, shocked but intense expression", False),
    ("extreme close-up of the main character's face, the blue holographic window reflected in his eyes, dark "
     "background, fierce focused stare", False),
    ("main character training alone in a dim gym at night, sweat on his face, a single overhead lamp, "
     "determined angry expression, white shirt only, no blazer", False),
    ("main character sitting at his desk in a bright classroom, the rival smirking behind him with arms "
     "crossed, flat daylight, main character glaring back over his shoulder", True),
    ("main character facing the rival in a school courtyard at sunset, warm golden light, tense atmosphere, "
     "both glaring at each other, wind in their hair", True),
    ("main character unleashing a powerful surge of blue energy around his fists, strong contrast, dramatic "
     "low angle, energy particles in the air, fierce battle cry expression", False),
    ("a mysterious teacher in a black scarf watches the main character from a balcony above, cool evening "
     "light, main character looks up toward the balcony with a defiant expression", False),
    ("main character and the rival walking side by side on a school road at dawn, soft pink and gold sky, "
     "rivals who respect each other, confident half-smiles", True),
]


def construire_prompt(scene: str, avec_rival: bool) -> str:
    fiches = f"{HEROS}. {RIVAL}. " if avec_rival else f"{HEROS}. "
    prompt = f"{STYLE}. {fiches}Scene: {scene}."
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
        "rival": RIVAL,
        "reussies": 0,
        "echecs": [],
        "images": [],
    }
    debut = time.time()

    for i in range(NB_IMAGES):
        scene, avec_rival = SCENES[i % len(SCENES)]
        prompt = construire_prompt(scene, avec_rival)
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
    print("Ouvre les images dans l'ordre : le héros et le rival sont-ils reconnaissables d'une scène à l'autre ?")
    return 0 if rapport["reussies"] else 1


if __name__ == "__main__":
    sys.exit(main())
