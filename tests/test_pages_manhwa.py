"""Test 7 : pages de manhwa (plusieurs cases dans une même image), à partir de FLUX.1 schnell.

FLUX.1 schnell sur Cloudflare ne sort que des images carrées (seuls `prompt` et `steps` sont documentés).
Deux façons d'obtenir une « page » avec plusieurs cases :

  A. assemblage : une image par case (même style et mêmes fiches de personnages que le Test 6), recadrée à un
     format différent (large, carré, un peu large) puis empilée dans une longue bande verticale avec des
     marges noires, comme un webtoon. C'est la bande qui défilera dans la vidéo.
  B. page_unique : une seule requête qui demande au modèle de dessiner toute la page avec ses cases.
     Coût 1 image par page, mais les cases sont petites (une page carrée) et la mise en page est aléatoire.

Les scènes, le style et les fiches viennent du Test 6 (tests/test_images_anime.py) pour rester identiques.

Variables d'environnement :
  CF_ACCOUNT_ID, CF_API_TOKEN  (obligatoires)
  MODE               assemblage, page_unique ou les_deux (défaut les_deux)
  NB_PAGES           nombre de pages (défaut 2)
  PANNEAUX_PAR_PAGE  cases par page pour l'assemblage (défaut 5, maximum 5 : 10 scènes disponibles)
  FOND               noir ou blanc (défaut noir)
  STEPS              défaut 4

Coût indicatif (environ 69 neurons par image, d'après le Test 6) : assemblage = NB_PAGES x PANNEAUX_PAR_PAGE images,
page_unique = NB_PAGES images. Les valeurs par défaut font 12 images, soit environ 830 neurons sur 10 000 par jour.

Sortie : out/pages/ (pages assemblées, pages uniques, cases) et out/pages_rapport.json
"""
import json
import os
import sys
import time
import urllib.error

from PIL import Image

import test_images_anime as base

MODE = os.environ.get("MODE", "les_deux")
NB_PAGES = int(os.environ.get("NB_PAGES", "2"))
PANNEAUX = min(int(os.environ.get("PANNEAUX_PAR_PAGE", "5")), 5)
FOND = os.environ.get("FOND", "noir")
COULEUR_FOND = (255, 255, 255) if FOND == "blanc" else (8, 8, 8)

LARGEUR = 1024  # largeur native des images du modèle
GOUTTIERE = 28  # marge noire entre deux cases et autour de la page
# Hauteurs de recadrage (largeur fixe 1024) : large 16:9, carré, légèrement large 5:4. Pas de agrandissement.
HAUTEURS = [576, 1024, 819, 576, 1024]
# Position verticale du recadrage (0 = haut, 1 = bas) : les visages sont plutôt dans le tiers haut de l'image.
POSITION_VERTICALE = 0.35


def recadrer(image: Image.Image, hauteur: int) -> Image.Image:
    """Recadre une image carrée à la largeur LARGEUR et à la hauteur demandée."""
    image = image.convert("RGB")
    if image.size != (LARGEUR, LARGEUR):
        image = image.resize((LARGEUR, LARGEUR))
    if hauteur >= LARGEUR:
        return image
    haut = int((LARGEUR - hauteur) * POSITION_VERTICALE)
    return image.crop((0, haut, LARGEUR, haut + hauteur))


def assembler(cases: list[Image.Image]) -> Image.Image:
    """Empile les cases en une bande verticale avec des marges."""
    hauteur_totale = GOUTTIERE + sum(case.height + GOUTTIERE for case in cases)
    page = Image.new("RGB", (LARGEUR + 2 * GOUTTIERE, hauteur_totale), COULEUR_FOND)
    y = GOUTTIERE
    for case in cases:
        page.paste(case, (GOUTTIERE, y))
        y += case.height + GOUTTIERE
    return page


def prompt_page_unique(indices: list[int]) -> tuple[str, int]:
    """Construit le prompt d'une page de plusieurs cases, en retirant des cases si le texte dépasse 2000 caractères."""
    cases = list(indices)
    while cases:
        avec_rival = any(base.SCENES[i % len(base.SCENES)][1] for i in cases)
        fiches = f"{base.HEROS}. {base.RIVAL}. " if avec_rival else f"{base.HEROS}. "
        descriptions = " ".join(
            f"Panel {n}: {base.SCENES[i % len(base.SCENES)][0]}." for n, i in enumerate(cases, start=1)
        )
        prompt = (
            f"{base.STYLE}. A single manhwa comic page divided into {len(cases)} separate panels "
            f"stacked vertically, thick black borders between the panels, each panel shows a different "
            f"scene, the same characters in every panel. {fiches}{descriptions}"
        )
        if len(prompt) <= 2000:
            return prompt, len(cases)
        cases.pop()
    raise ValueError("Impossible de construire un prompt de page")


def main() -> int:
    if not base.ACCOUNT_ID or not base.API_TOKEN:
        print("CF_ACCOUNT_ID et CF_API_TOKEN doivent être définis (secrets GitHub).")
        return 2
    if MODE not in ("assemblage", "page_unique", "les_deux"):
        print(f"MODE inconnu : {MODE}")
        return 2

    os.makedirs("out/pages/cases", exist_ok=True)
    rapport = {
        "modele": base.MODEL,
        "steps": base.STEPS,
        "mode": MODE,
        "pages_demandees": NB_PAGES,
        "cases_par_page": PANNEAUX,
        "images_generees": 0,
        "echecs": [],
        "pages": [],
    }
    debut = time.time()
    limite_atteinte = False

    def generer(prompt: str, etiquette: str) -> bytes | None:
        nonlocal limite_atteinte
        try:
            image = base.generer(prompt)
        except urllib.error.HTTPError as erreur:
            detail = erreur.read().decode(errors="replace")[:300]
            print(f"{etiquette} : HTTP {erreur.code} {detail}")
            rapport["echecs"].append({"etiquette": etiquette, "code": erreur.code, "detail": detail})
            if erreur.code == 429 or "limit" in detail.lower():
                limite_atteinte = True
            return None
        except Exception as erreur:  # noqa: BLE001
            print(f"{etiquette} : erreur {erreur}")
            rapport["echecs"].append({"etiquette": etiquette, "detail": str(erreur)})
            return None
        rapport["images_generees"] += 1
        return image

    for page_numero in range(1, NB_PAGES + 1):
        if limite_atteinte:
            print("Limite atteinte : arrêt du test.")
            break
        premiere_scene = (page_numero - 1) * PANNEAUX
        indices = [premiere_scene + k for k in range(PANNEAUX)]
        entree = {"page": page_numero, "scenes": [i % len(base.SCENES) + 1 for i in indices]}

        if MODE in ("assemblage", "les_deux"):
            cases = []
            for rang, i in enumerate(indices):
                scene, avec_rival = base.SCENES[i % len(base.SCENES)]
                octets = generer(base.construire_prompt(scene, avec_rival), f"page {page_numero} case {rang + 1}")
                if octets is None:
                    if limite_atteinte:
                        break
                    continue
                chemin_case = f"out/pages/cases/page{page_numero:02d}_case{rang + 1}.jpg"
                with open(chemin_case, "wb") as fichier:
                    fichier.write(octets)
                carre = Image.open(chemin_case)
                cases.append(recadrer(carre, HAUTEURS[rang % len(HAUTEURS)]))
            if cases:
                page = assembler(cases)
                chemin = f"out/pages/page_assemblee_{page_numero:02d}.jpg"
                page.save(chemin, quality=92)
                entree["assemblage"] = {"fichier": chemin, "cases": len(cases), "taille": list(page.size)}
                print(f"Page {page_numero} assemblée : {len(cases)} cases, {page.size[0]}x{page.size[1]}")

        if MODE in ("page_unique", "les_deux") and not limite_atteinte:
            prompt, nb_cases = prompt_page_unique(indices[:4])
            octets = generer(prompt, f"page {page_numero} unique")
            if octets is not None:
                chemin = f"out/pages/page_unique_{page_numero:02d}.jpg"
                with open(chemin, "wb") as fichier:
                    fichier.write(octets)
                entree["page_unique"] = {"fichier": chemin, "cases_demandees": nb_cases, "prompt": prompt}
                print(f"Page {page_numero} unique : {nb_cases} cases demandées")

        rapport["pages"].append(entree)

    rapport["duree_totale_s"] = round(time.time() - debut, 1)
    with open("out/pages_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)

    print(f"\n{rapport['images_generees']} images générées en {rapport['duree_totale_s']} s.")
    print("Compare page_assemblee_* (case par case, bande verticale) et page_unique_* (tout dans une image).")
    return 0 if rapport["images_generees"] else 1


if __name__ == "__main__":
    sys.exit(main())
