# Références : systèmes existants analysés

## Manwha-Recap-Kit (knulls28)

- Repo : https://github.com/knulls28/Manwha-Recap-Kit (commit analysé `7447223`, 2026-11-23, un seul commit, environ 1 900 lignes de Python).
- Licence : le README annonce MIT, mais il n'y a pas de fichier `LICENSE` dans le repo : à ne pas supposer, demander à l'auteur avant de copier du code tel quel.

### Ce que c'est

Un outil de **résumés vidéo de chapitres existants** (courtes vidéos de 90 à 125 secondes, 9:16 pour Shorts, TikTok et Reels). Il part de **chapitres de manhwa déjà publiés** (archives CBZ ou ZIP, y compris des pages venant de scanlations), les découpe en cases, fait écrire un script par un agent IA, génère la voix, les sous-titres, puis assemble la vidéo.

Il ne génère **pas** d'images ni d'histoires, ne publie pas sur YouTube, ne tourne pas tout seul et n'a pas de tableau de bord : il faut un humain (ou un agent interactif) pour fournir les chapitres et lancer chaque vidéo.

### Utile pour IkarTales

| Élément | Pourquoi c'est utile | Limite |
|---|---|---|
| Défilement vertical sans tremblement (`modules/story_sync.py`, `motion.py`) | Rendu image par image avec Pillow en sous-pixels, envoyé à FFmpeg : évite le tremblement d'1 pixel des filtres `zoompan` et `crop`. C'est exactement l'effet « bande verticale qui défile » visé. | Conçu pour 20 cases et 90 secondes. Pour 1 h il faudra mesurer le temps de rendu (108 000 images à 30 i/s). |
| Voix `edge-tts` avec sous-titres par mot (`narrator.py`) | Gratuit, sans clé, rapide (service en ligne), voix françaises disponibles, sous-titres de 3 mots calés sur les mots prononcés. Alternative sérieuse à Kokoro (qui prend environ 2 h de calcul pour 3 h d'audio). | Service **non officiel** de Microsoft : à tester depuis GitHub Actions (blocages possibles). |
| Cache par scène (hash MD5 du texte) | Évite de régénérer la voix d'une scène inchangée. | |
| Fond flou autour d'une case (`formatter.py`) | Remplit un écran 16:9 autour d'une case étroite. | |
| Rendu parallèle (`ThreadPoolExecutor`) | Utilise tous les cœurs : les runners publics GitHub en ont 4. | |

### Pas utile ou à éviter

- Découpage des cases (`slicer.py`) : inutile si les planches sont générées par IA à la bonne forme.
- Tout le flux « chapitres existants » : il suppose des pages copiées d'une œuvre publiée, ce qui n'est pas le cas d'IkarTales (images générées).
- Format court 9:16, structure fixe de 10 scènes, filigrane « Nulls Recap », règles propres à l'auteur.
- Le guide Colab : il décrit un lancement manuel dans un navigateur, incompatible avec l'automatisation visée.

### Verdict

Source d'idées et de morceaux de code (moteur de défilement, narration `edge-tts`), pas un système à adopter. Aucun remplacement du pipeline prévu.

## Systèmes existants à chercher ensuite (non faits)

Pour ne pas reconstruire ce qui existe, chercher des dépôts qui couvrent une partie précise :

1. Pipelines complets « chaîne YouTube automatique » : histoire, images, voix, montage et publication, sans humain. Vérifier : maintenu, licence claire, tourne sans interface.
2. **Cohérence d'un personnage** d'une image à l'autre (workflows ComfyUI avec LoRA ou IP-Adapter, ou scripts `diffusers` pour Kaggle).
3. Publication YouTube automatique par API (jeton de rafraîchissement, quotas).
