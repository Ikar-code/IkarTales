"""Test 3 : écriture d'une histoire par morceaux avec Gemini (API gratuite), en français et à la première personne.

On génère d'abord une « bible » (personnage, règles du système, arcs), puis NB_MORCEAUX morceaux qui s'enchaînent,
chacun recevant la bible et un résumé du morceau précédent. On mesure : nombre de mots, erreurs de quota, durée.

Variables d'environnement :
  GEMINI_API_KEY  (obligatoire, clé de Google AI Studio)
  GEMINI_MODEL    (défaut gemini-2.5-flash ; à changer si le modèle n'est plus disponible)
  NB_MORCEAUX     (défaut 3)
  MOTS_PAR_MORCEAU (défaut 1500)
  UNIVERS         (défaut : texte neutre ci-dessous)

Sortie : out/script_bible.json, out/script_morceau_N.txt et out/script_rapport.json
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

CLE = os.environ.get("GEMINI_API_KEY", "")
MODELE = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
NB_MORCEAUX = int(os.environ.get("NB_MORCEAUX", "3"))
MOTS = int(os.environ.get("MOTS_PAR_MORCEAU", "1500"))
UNIVERS = os.environ.get(
    "UNIVERS",
    "une académie de héros où chaque élève possède un pouvoir classé de F à S",
)


def appeler(prompt: str, json_mode: bool = False) -> tuple[str, dict]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELE}:generateContent"
    corps = {"contents": [{"parts": [{"text": prompt}]}]}
    if json_mode:
        corps["generationConfig"] = {"responseMimeType": "application/json"}
    donnees = json.dumps(corps).encode()

    for tentative in range(1, 5):
        requete = urllib.request.Request(
            url,
            data=donnees,
            headers={"Content-Type": "application/json", "x-goog-api-key": CLE},
            method="POST",
        )
        try:
            with urllib.request.urlopen(requete, timeout=180) as reponse:
                resultat = json.loads(reponse.read())
            texte = resultat["candidates"][0]["content"]["parts"][0]["text"]
            return texte, resultat.get("usageMetadata", {})
        except urllib.error.HTTPError as erreur:
            detail = erreur.read().decode(errors="replace")[:300]
            print(f"  HTTP {erreur.code} (tentative {tentative}) : {detail}")
            if erreur.code in (429, 500, 503) and tentative < 4:
                time.sleep(20 * tentative)
                continue
            raise
    raise RuntimeError("Échec après plusieurs tentatives")


def main() -> int:
    if not CLE:
        print("GEMINI_API_KEY doit être défini (secret GitHub).")
        return 2

    os.makedirs("out", exist_ok=True)
    rapport = {"modele": MODELE, "morceaux": [], "erreurs": []}
    debut = time.time()

    prompt_bible = (
        f"Invente une histoire originale dans {UNIVERS}. Le héros est raconté à la première personne, "
        "il est réincarné avec un « système » qui transforme chaque limite dépassée en points d'amélioration. "
        "Réponds en JSON avec les clés : heros (nom, caractère, pouvoir de départ), regles_du_systeme (liste), "
        "arcs (liste de 5 arcs avec titre et résumé en 2 phrases). Tout en français."
    )
    try:
        bible_texte, usage = appeler(prompt_bible, json_mode=True)
    except Exception as erreur:  # noqa: BLE001
        print(f"Impossible de créer la bible : {erreur}")
        return 1
    with open("out/script_bible.json", "w", encoding="utf-8") as fichier:
        fichier.write(bible_texte)
    print(f"Bible créée ({usage.get('totalTokenCount', '?')} tokens).")

    resume_precedent = "Aucun : c'est le début de l'histoire."
    for numero in range(1, NB_MORCEAUX + 1):
        prompt = (
            "Tu écris le texte narré d'une longue vidéo de manhwa, en français, à la première personne, "
            "ton dramatique mais clair, sans titres ni listes, uniquement le récit.\n\n"
            f"BIBLE DE L'HISTOIRE :\n{bible_texte}\n\n"
            f"RÉSUMÉ DU MORCEAU PRÉCÉDENT : {resume_precedent}\n\n"
            f"Écris le morceau {numero} sur {NB_MORCEAUX} : environ {MOTS} mots, il doit enchaîner avec le résumé, "
            "respecter la bible et finir sur une situation ouverte."
        )
        t0 = time.time()
        try:
            texte, usage = appeler(prompt)
        except Exception as erreur:  # noqa: BLE001
            rapport["erreurs"].append({"morceau": numero, "detail": str(erreur)})
            print(f"Morceau {numero} : échec ({erreur})")
            break

        nb_mots = len(texte.split())
        with open(f"out/script_morceau_{numero}.txt", "w", encoding="utf-8") as fichier:
            fichier.write(texte)
        rapport["morceaux"].append(
            {
                "numero": numero,
                "mots": nb_mots,
                "tokens": usage.get("totalTokenCount"),
                "secondes": round(time.time() - t0, 1),
            }
        )
        print(f"Morceau {numero} : {nb_mots} mots demandés {MOTS}.")

        try:
            resume_precedent, _ = appeler(
                "Résume en 4 phrases ce passage d'histoire, en gardant les noms et les événements clés :\n\n" + texte
            )
        except Exception as erreur:  # noqa: BLE001
            rapport["erreurs"].append({"morceau": numero, "detail": f"résumé : {erreur}"})
            resume_precedent = texte[-800:]

    rapport["duree_totale_s"] = round(time.time() - debut, 1)
    with open("out/script_rapport.json", "w", encoding="utf-8") as fichier:
        json.dump(rapport, fichier, ensure_ascii=False, indent=2)
    print(json.dumps(rapport, ensure_ascii=False, indent=2))
    return 0 if rapport["morceaux"] else 1


if __name__ == "__main__":
    sys.exit(main())
