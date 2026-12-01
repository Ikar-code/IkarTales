"""Test 4 : envoyer une vidéo de test EN PRIVÉ sur YouTube avec l'API, sans passer par le site.

Variables d'environnement (secrets GitHub) :
  YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Argument : chemin de la vidéo à envoyer (défaut out/test_video.mp4)

Le résultat dit si l'API accepte l'envoi et dans quel mode la vidéo se retrouve (privé attendu).
Supprime ensuite la vidéo de test à la main dans YouTube Studio.
"""
import json
import os
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

CHEMIN = sys.argv[1] if len(sys.argv) > 1 else "out/test_video.mp4"
PORTEE = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]


def main() -> int:
    identifiant = os.environ.get("YT_CLIENT_ID", "")
    secret = os.environ.get("YT_CLIENT_SECRET", "")
    jeton = os.environ.get("YT_REFRESH_TOKEN", "")
    if not (identifiant and secret and jeton):
        print("YT_CLIENT_ID, YT_CLIENT_SECRET et YT_REFRESH_TOKEN doivent être définis (secrets GitHub).")
        return 2
    if not os.path.exists(CHEMIN):
        print(f"Vidéo introuvable : {CHEMIN}")
        return 2

    identifiants = Credentials(
        None,
        refresh_token=jeton,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=identifiant,
        client_secret=secret,
        scopes=PORTEE,
    )
    identifiants.refresh(Request())
    youtube = build("youtube", "v3", credentials=identifiants)

    corps = {
        "snippet": {
            "title": "Test API IkarTales (à supprimer)",
            "description": "Vidéo de test envoyée par l'API.",
            "categoryId": "1",
        },
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(CHEMIN, mimetype="video/mp4", resumable=True)

    try:
        requete = youtube.videos().insert(part="snippet,status", body=corps, media_body=media)
        reponse = None
        while reponse is None:
            etat, reponse = requete.next_chunk()
            if etat:
                print(f"Envoi : {int(etat.progress() * 100)} %")
    except HttpError as erreur:
        print(f"Échec de l'envoi : {erreur.status_code} {erreur.content.decode(errors='replace')[:400]}")
        return 1

    identifiant_video = reponse["id"]
    statut = youtube.videos().list(part="status", id=identifiant_video).execute()
    print(json.dumps({"id": identifiant_video, "statut": statut.get("items", [{}])[0].get("status")}, indent=2))
    print("Supprime cette vidéo de test dans YouTube Studio.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
