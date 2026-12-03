# IkarTales (MangaStudio AI)

Chaîne YouTube de longues vidéos « manhwa » générées par IA, avec un pipeline qui tourne **tout seul, dans le cloud, sans intervention humaine**.

> État au 2026-12-01 : conception et tests de faisabilité. Le pipeline de production n'existe pas encore.

## Objectif

- Chaîne YouTube dans le style de Quietly, BorutoManhwa et MangaLab07, avec la même méthode de production de vidéos IA.
- Automatiser au maximum : recherche d'histoires, écriture, narration, illustrations, montage, préparation à la publication.
- **Budget : 0 €.** Solutions gratuites uniquement au départ.
- Rien en local : tout doit tourner dans le cloud (GitHub Actions, Supabase, etc.).
- Un tableau de bord avec les statistiques YouTube.

## Format visé

- Vidéos de **1 h minimum**, style manga / manhwa, toujours du **point de vue du protagoniste** (première personne).
- **Langue : français.**
- **Univers : existants** (choix assumé, voir les risques dans [docs/decisions.md](docs/decisions.md)).
- Cadence de départ voulue : 1 vidéo par jour. Cadence réaliste proposée au début : 3 à 4 vidéos d'1 h par semaine, puis montée en charge selon les quotas mesurés.

## Architecture envisagée (à valider par les tests)

| Couche | Piste |
|---|---|
| Orchestration | GitHub Actions planifié (dépôt public : minutes gratuites et illimitées) |
| Mémoire | Supabase (histoires, arcs, « bible » de l'histoire, statistiques, file d'attente) |
| Scripts | Gemini ou Groq (API gratuites à quota), écriture par morceaux |
| Images | GPU gratuit Kaggle, ou Cloudflare Workers AI (FLUX.1 schnell) |
| Voix | Kokoro sur CPU |
| Montage | FFmpeg (bande verticale qui défile) |
| Publication | API YouTube Data v3 |
| Tableau de bord | Supabase + page web, données YouTube Analytics |

Rien de cela n'est figé : voir [docs/cahier-des-charges.md](docs/cahier-des-charges.md).

## Contenu du repo

- [docs/cahier-des-charges.md](docs/cahier-des-charges.md) : ce qui est validé et ce qui reste une proposition.
- [docs/decisions.md](docs/decisions.md) : journal des décisions et des risques.
- [docs/tests-faisabilite.md](docs/tests-faisabilite.md) : comment lancer les huit tests (le Test 8 enchaîne toute la chaîne en un seul essai) et quelles clés préparer.
- [docs/references.md](docs/references.md) : systèmes existants analysés (Manwha-Recap-Kit) et ce qu'on peut en reprendre.
- `pipeline/` : démo de bout en bout (script → voix → images → vidéo MP4). Workflow « Pipeline démo ».
- `tests/` : scripts des tests de faisabilité.
- `.github/workflows/` : un workflow par test, à lancer à la main depuis l'onglet Actions.

## Sécurité

Le dépôt est **public** : aucune clé d'API dans le code. Toutes les clés vont dans *Settings → Secrets and variables → Actions*.
