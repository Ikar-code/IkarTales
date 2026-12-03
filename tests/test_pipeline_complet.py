"""Test 8 : toute la chaîne en un seul essai, de l'histoire à la vidéo.

Étapes (chacune est chronométrée et notée OK ou ÉCHEC dans le rapport) :
  1. histoire  : Gemini écrit, en JSON, N pages. Chaque page = un texte narré en français (première personne)
                 + 4 descriptions visuelles en anglais pour les 4 cases de la page.
  2. images    : une PAGE UNIQUE par page (une image avec toutes les cases), via FLUX.1 schnell (Cloudflare),
                 avec le style et les fiches de personnages du Test 6.
  3. voix      : une piste audio par page (Edge TTS par défaut, Kokoro en option). La voix est l'horloge maîtresse :
                 la durée d'une page à l'écran = la durée de sa voix.
  4. video     : un segment 1280x720 par page (page nette au centre, fond flou, zoom lent) puis assemblage sans
                 réencodage.
L'envoi YouTube en privé est une étape séparée du workflow (voir test-pipeline-complet.yml).

Variables d'environnement :
  CF_ACCOUNT_ID, CF_API_TOKEN  (obligatoires)
  GEMINI_API_KEY               (obligatoire) ; GEMINI_MODEL (vide = choisi automatiquement parmi les modèles « flash »)
  NB_PAGES        nombre de pages (défaut 3, minimum 2)
  MOTS_PAR_PAGE   mots de narration par page (défaut 80, environ 30 secondes de voix)
  MOTEUR_VOIX     edge (défaut) ou kokoro
  VOIX            edge : fr-FR-HenriNeural (défaut) ; kokoro : ff_siwis
  UNIVERS         décor de l'histoire (texte libre)
  STEPS           étapes de diffusion des images (défaut 4)
  NEURONS_PAR_IMAGE  coût supposé d'une image, pour l'extrapolation (défaut 69, valeur relevée au Test 6)

Sortie : out/pipeline/ (histoire.json, page_N.jpg, voix_N.*, video_finale.mp4, rapport.json, resume.md)
"""
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import test_images_anime as base
import test_script_gemini as gem

NB_PAGES = max(2, int(os.environ.get("NB_PAGES", "3")))
MOTS = int(os.environ.get("MOTS_PAR_PAGE", "80"))
MOTEUR = os.environ.get("MOTEUR_VOIX", "edge")
VOIX = os.environ.get("VOIX", "").strip() or ("ff_siwis" if MOTEUR == "kokoro" else "fr-FR-HenriNeural")
UNIVERS = os.environ.get("UNIVERS", "").strip() or "une académie de héros où chaque élève possède un pouvoir classé de F à S"
NEURONS = float(os.environ.get("NEURONS_PAR_IMAGE", "69"))
QUOTA_NEURONS_JOUR = 10000
SORTIE = "out/pipeline"
FPS = 25


class LimiteQuota(Exception):
    """Le service a répondu 429 : inutile de réessayer."""


# ---------------------------------------------------------------- étape 1 : histoire

def modeles_candidats() -> list[str]:
    """Modèle imposé par GEMINI_MODEL, sinon les trois modèles « flash » les plus récents de l'API."""
    impose = os.environ.get("GEMINI_MODEL", "").strip()
    if impose:
        return [impose]
    try:
        requete = urllib.request.Request(
            "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
            headers={"x-goog-api-key": gem.CLE},
        )
        with urllib.request.urlopen(requete, timeout=60) as reponse:
            donnees = json.loads(reponse.read())
        noms = []
        for modele in donnees.get("models", []):
            nom = modele["name"].removeprefix("models/")
            if "generateContent" in modele.get("supportedGenerationMethods", []) and re.fullmatch(
                r"gemini-\d+(\.\d+)?-flash", nom
            ):
                noms.append(nom)
        noms.sort(key=lambda n: float(re.search(r"gemini-(\d+(?:\.\d+)?)", n).group(1)), reverse=True)
        if noms:
            return noms[:3]
    except Exception as erreur:  # noqa: BLE001
        print(f"Liste des modèles Gemini indisponible ({erreur}) : modèle par défaut.")
    return ["gemini-2.5-flash"]


def valider_histoire(texte: str) -> dict:
    texte = texte.strip()
    texte = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte)
    histoire = json.loads(texte)
    # Certains modèles renvoient une liste : [ {titre, pages} ] ou directement la liste des pages.
    if isinstance(histoire, list):
        if histoire and isinstance(histoire[0], dict) and "pages" in histoire[0]:
            histoire = histoire[0]
        else:
            histoire = {"titre": "Sans titre", "pages": histoire}
    pages = histoire.get("pages")
    if not isinstance(pages, list) or len(pages) < 2:
        raise ValueError("Moins de 2 pages dans la réponse")
    propres = []
    for page in pages[:NB_PAGES]:
        if not isinstance(page, dict):
            raise ValueError("Une page n'est pas un objet JSON")
        narration = str(page.get("narration", "")).strip()
        cases = [str(c).strip() for c in page.get("cases", []) if str(c).strip()]
        if not narration or len(cases) < 2:
            raise ValueError("Une page n'a pas de narration ou a moins de 2 cases")
        propres.append({"narration": narration, "cases": [c[:220] for c in cases[:4]], "rival": bool(page.get("rival"))})
    return {"titre": str(histoire.get("titre", "Sans titre")), "pages": propres}


def ecrire_histoire() -> tuple[dict, dict]:
    prompt = (
        f"Écris le début d'une histoire de manhwa dans {UNIVERS}. Le héros est raconté à la première personne "
        "(« je »), il est réincarné avec un « système » qui transforme chaque limite dépassée en puissance. "
        f"Réponds uniquement en JSON : {{\"titre\": \"...\", \"pages\": [{{\"narration\": \"...\", \"cases\": "
        f"[\"...\", \"...\", \"...\", \"...\"], \"rival\": false}}]}} avec exactement {NB_PAGES} pages.\n"
        f"- narration : environ {MOTS} mots, en français, ton dramatique mais clair, sans titre ni liste, qui enchaîne "
        "avec la page précédente.\n"
        "- cases : 4 descriptions visuelles EN ANGLAIS, une par case de la page, qui illustrent la narration dans "
        "l'ordre. Appelle toujours le héros « main character » et l'autre personnage « the rival ». Décris l'action, "
        "le cadrage et la lumière. Aucun texte, aucune bulle, aucun nom de personne. 180 caractères maximum chacune.\n"
        "- rival : true seulement si le rival apparaît dans les cases de cette page."
    )
    erreurs = []
    for modele in modeles_candidats():
        gem.MODELE = modele
        try:
            texte, usage = gem.appeler(prompt, json_mode=True)
            return valider_histoire(texte), {"modele": modele, "tokens": usage.get("totalTokenCount")}
        except Exception as erreur:  # noqa: BLE001
            erreurs.append(f"{modele} : {erreur}")
            print(f"Histoire : échec avec {modele} ({erreur})")
    raise RuntimeError(" | ".join(erreurs))


# ---------------------------------------------------------------- étape 2 : images (page unique)

def prompt_page(cases: list[str], rival: bool) -> tuple[str, int]:
    cases = [c.rstrip(". ") for c in cases][:4]
    while True:
        fiches = f"{base.HEROS}. {base.RIVAL}. " if rival else f"{base.HEROS}. "
        descriptions = " ".join(f"Panel {n}: {c}." for n, c in enumerate(cases, start=1))
        prompt = (
            f"{base.STYLE}. A single manhwa comic page divided into {len(cases)} separate panels "
            f"stacked vertically, thick black borders between the panels, each panel shows a different "
            f"scene, the same characters in every panel. {fiches}{descriptions}"
        )
        if len(prompt) <= 2000 or len(cases) <= 2:
            return prompt[:2000], len(cases)
        cases.pop()


def image_page(prompt: str) -> bytes:
    derniere = None
    for tentative in range(1, 4):
        try:
            return base.generer(prompt)
        except urllib.error.HTTPError as erreur:
            detail = erreur.read().decode(errors="replace")[:300]
            if erreur.code == 429 or "limit" in detail.lower():
                raise LimiteQuota(detail) from erreur
            derniere = f"HTTP {erreur.code} {detail}"
        except Exception as erreur:  # noqa: BLE001
            derniere = str(erreur)
        print(f"  image : tentative {tentative} échouée ({derniere})")
        time.sleep(5 * tentative)
    raise RuntimeError(derniere)


# ---------------------------------------------------------------- étape 3 : voix

_kokoro = {}


def voix_edge(texte: str, chemin: str) -> None:
    import test_voix_edge as edge

    derniere = None
    for tentative in range(1, 4):
        try:
            audio, _ = asyncio.run(edge.synthetiser(texte, VOIX))
            with open(chemin, "wb") as fichier:
                fichier.write(audio)
            return
        except Exception as erreur:  # noqa: BLE001
            derniere = f"{type(erreur).__name__} {str(erreur)[:200]}"
            print(f"  voix edge : tentative {tentative} échouée ({derniere})")
            time.sleep(3 * tentative)
    raise RuntimeError(derniere)


def voix_kokoro(texte: str, chemin: str) -> None:
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline

    if "pipeline" not in _kokoro:
        _kokoro["pipeline"] = KPipeline(lang_code="f")
    morceaux = []
    for _, _, audio in _kokoro["pipeline"](texte, voice=VOIX, speed=1.0, split_pattern=r"\n+"):
        morceaux.append(audio.numpy() if hasattr(audio, "numpy") else np.asarray(audio))
    if not morceaux:
        raise RuntimeError("Kokoro n'a rien généré")
    sf.write(chemin, np.concatenate(morceaux), 24000)


def duree_media(chemin: str) -> float:
    sortie = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", chemin],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(sortie.stdout.strip())


# ---------------------------------------------------------------- étape 4 : vidéo

def segment_video(image: str, audio: str, duree: float, sortie: str) -> None:
    n = int(math.ceil(duree * FPS)) + 1
    filtre = (
        "[0:v]split=2[a][b];"
        "[a]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=30:5,eq=brightness=-0.2,"
        f"zoompan=z=1:d={n}:s=1280x720:fps={FPS}[bg];"
        f"[b]scale=1920:1920,zoompan=z='1+0.08*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={n}:s=720x720:fps={FPS}[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]"
    )
    commande = [
        "ffmpeg", "-y", "-loglevel", "error", "-i", image, "-i", audio,
        "-filter_complex", filtre, "-map", "[v]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-t", f"{duree:.3f}", sortie,
    ]
    resultat = subprocess.run(commande, capture_output=True, text=True)
    if resultat.returncode != 0:
        raise RuntimeError(f"ffmpeg : {resultat.stderr[-400:]}")


def assembler_video(segments: list[str], sortie: str) -> None:
    liste = os.path.join(SORTIE, "segments.txt")
    with open(liste, "w", encoding="utf-8") as fichier:
        for segment in segments:
            fichier.write(f"file '{os.path.abspath(segment)}'\n")
    resultat = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", liste, "-c", "copy", sortie],
        capture_output=True,
        text=True,
    )
    if resultat.returncode != 0:
        raise RuntimeError(f"ffmpeg concat : {resultat.stderr[-400:]}")


# ---------------------------------------------------------------- rapport

def ecrire_resume(rapport: dict) -> str:
    lignes = [f"## Test 8 : pipeline complet ({'OK' if rapport['succes'] else 'ÉCHEC'})", "", "| Étape | Résultat | Durée | Détail |", "|---|---|---|---|"]
    for etape in rapport["etapes"]:
        lignes.append(
            f"| {etape['nom']} | {'OK' if etape['ok'] else 'ÉCHEC'} | {etape['secondes']} s | {etape.get('detail', '')} |"
        )
    video = rapport.get("video")
    if video:
        lignes += ["", f"Vidéo finale : {video['duree_s']} s, {video['mo']} Mo.", ""]
    extra = rapport.get("extrapolation")
    if extra:
        lignes += [
            "### Extrapolation pour une vidéo d'1 heure (estimation à partir de cet essai)",
            "",
            f"- Pages à générer : environ {extra['pages_pour_1h']}.",
            f"- Neurons Cloudflare : environ {extra['neurons_pour_1h']} sur {QUOTA_NEURONS_JOUR} par jour "
            f"({extra['part_du_quota_pct']} % du quota), avec {NEURONS:g} neurons par image supposés.",
            f"- Temps de calcul total : environ {extra['calcul_min_pour_1h']} min (une exécution GitHub est limitée à 6 h).",
        ]
    if rapport.get("pages"):
        lignes += ["", "### Pages", "", "| Page | Mots | Voix (s) | Cases | Image |", "|---|---|---|---|---|"]
        for page in rapport["pages"]:
            lignes.append(
                f"| {page['page']} | {page.get('mots', '')} | {page.get('voix_s', '')} | {page.get('cases', '')} | "
                f"{'OK' if page.get('image') else 'ÉCHEC'} |"
            )
    return "\n".join(lignes) + "\n"


def main() -> int:
    manquants = [nom for nom, valeur in (("CF_ACCOUNT_ID", base.ACCOUNT_ID), ("CF_API_TOKEN", base.API_TOKEN), ("GEMINI_API_KEY", gem.CLE)) if not valeur]
    if manquants:
        print("Variables manquantes (secrets GitHub) : " + ", ".join(manquants))
        return 2
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("ffmpeg et ffprobe sont nécessaires.")
        return 2

    os.makedirs(SORTIE, exist_ok=True)
    rapport = {"succes": False, "moteur_voix": MOTEUR, "voix": VOIX, "pages_demandees": NB_PAGES, "etapes": [], "pages": []}
    debut = time.time()

    def etape(nom: str, fonction):
        t0 = time.time()
        try:
            detail = fonction()
            rapport["etapes"].append({"nom": nom, "ok": True, "secondes": round(time.time() - t0, 1), "detail": detail or ""})
            print(f"[OK] {nom} ({round(time.time() - t0, 1)} s)")
            return True
        except Exception as erreur:  # noqa: BLE001
            message = f"{type(erreur).__name__} : {str(erreur)[:300]}"
            rapport["etapes"].append({"nom": nom, "ok": False, "secondes": round(time.time() - t0, 1), "detail": message})
            print(f"[ÉCHEC] {nom} : {message}")
            return False

    contexte = {}

    def faire_histoire():
        histoire, infos = ecrire_histoire()
        contexte["histoire"] = histoire
        with open(f"{SORTIE}/histoire.json", "w", encoding="utf-8") as fichier:
            json.dump(histoire, fichier, ensure_ascii=False, indent=2)
        for numero, page in enumerate(histoire["pages"], start=1):
            rapport["pages"].append({"page": numero, "mots": len(page["narration"].split()), "cases": len(page["cases"])})
        return f"{len(histoire['pages'])} pages, modèle {infos['modele']}"

    def faire_images():
        for numero, page in enumerate(contexte["histoire"]["pages"], start=1):
            prompt, nb_cases = prompt_page(page["cases"], page["rival"])
            octets = image_page(prompt)
            chemin = f"{SORTIE}/page_{numero}.jpg"
            with open(chemin, "wb") as fichier:
                fichier.write(octets)
            rapport["pages"][numero - 1].update({"image": chemin, "cases": nb_cases, "prompt": prompt})
        return f"{len(contexte['histoire']['pages'])} pages uniques"

    def faire_voix():
        extension = "wav" if MOTEUR == "kokoro" else "mp3"
        total = 0.0
        for numero, page in enumerate(contexte["histoire"]["pages"], start=1):
            chemin = f"{SORTIE}/voix_{numero}.{extension}"
            (voix_kokoro if MOTEUR == "kokoro" else voix_edge)(page["narration"], chemin)
            duree = duree_media(chemin)
            total += duree
            rapport["pages"][numero - 1].update({"audio": chemin, "voix_s": round(duree, 1)})
        return f"{round(total, 1)} s de voix ({MOTEUR}, {VOIX})"

    def faire_video():
        segments = []
        for numero, page in enumerate(rapport["pages"], start=1):
            segment = f"{SORTIE}/segment_{numero}.mp4"
            segment_video(page["image"], page["audio"], duree_media(page["audio"]), segment)
            segments.append(segment)
        finale = f"{SORTIE}/video_finale.mp4"
        assembler_video(segments, finale)
        duree = duree_media(finale)
        rapport["video"] = {"fichier": finale, "duree_s": round(duree, 1), "mo": round(os.path.getsize(finale) / 1e6, 1)}
        return f"{round(duree, 1)} s"

    ok = etape("1. Histoire (Gemini)", faire_histoire)
    ok = ok and etape("2. Images, page unique (Cloudflare)", faire_images)
    ok = ok and etape("3. Voix", faire_voix)
    ok = ok and etape("4. Vidéo (FFmpeg)", faire_video)

    rapport["succes"] = bool(ok)
    rapport["duree_totale_s"] = round(time.time() - debut, 1)
    video = rapport.get("video")
    if ok and video and video["duree_s"] > 0:
        pages_pour_1h = math.ceil(3600 / (video["duree_s"] / len(rapport["pages"])))
        neurons = round(pages_pour_1h * NEURONS)
        rapport["extrapolation"] = {
            "pages_pour_1h": pages_pour_1h,
            "neurons_pour_1h": neurons,
            "part_du_quota_pct": round(100 * neurons / QUOTA_NEURONS_JOUR),
            "calcul_min_pour_1h": round(rapport["duree_totale_s"] / video["duree_s"] * 60),
        }

    with open(f"{SORTIE}/rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)
    resume = ecrire_resume(rapport)
    with open(f"{SORTIE}/resume.md", "w", encoding="utf-8") as fichier:
        fichier.write(resume)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fichier:
            fichier.write(resume)

    print("\n" + resume)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
