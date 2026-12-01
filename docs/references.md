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

## Pipelines « chaîne YouTube automatique » (recherche du 2026-12-01)

Sept dépôts publics lus (code lu, **rien exécuté**). Aucun ne fait notre format (planches de manhwa générées qui défilent, 1 h et plus, en français) : ce sont des sources d'idées et de morceaux.

| Dépôt | Licence | Dernier commit | Ce qu'il fait | Utile pour IkarTales |
|---|---|---|---|---|
| ahmed1813544/Auto_LongForm_VideoEngine | MIT | 2026-10-03 | Vidéos de 30 min à 3 h à partir d'un texte : voix `edge-tts` phrase par phrase avec cache, sous-titres, fond de vidéos libres. Testé sous Windows seulement. | **Oui, pour l'architecture longue durée** : la voix est l'horloge maîtresse, rendu par segments de 9 min maximum, assemblage `concat -c copy` sans réencodage, état repris après arrêt. Attention au disque : environ 2,6 Go pour 30 min, donc 15 Go pour 3 h, ce qui dépasse l'espace d'un runner GitHub (à mesurer avec un encodage plus léger). |
| hammaadban111-art/my-youtube-agent | aucune | 2026-12-01 | Chaîne tournant sur GitHub Actions (script, voix `edge-tts`, vidéos Pexels, envoi YouTube), très complet (26 000 lignes). | **Leçon clé** : 28 exécutions planifiées ont échoué parce que le modèle d'IA était indisponible, donc les histoires sont écrites **une semaine à l'avance** et stockées dans le repo, et chaque exécution n'a plus qu'à en lire une. À copier comme principe. Pas de licence : ne pas copier le code. |
| shorbh/yt-autopilot | aucune | 2026-11-30 | Cycle hebdomadaire sur GitHub Actions : Gemini gratuit, `edge-tts`, Pexels, envoi et analyse YouTube. | **Procédure YouTube à suivre** (voir ci-dessous). Pas de licence. |
| nhebert16/ai-longform-generator | MIT | 2026-11-05 | Histoires de 8 à 12 min avec chapitres, miniatures IA, envoi YouTube planifié, suivi SQLite. Utilise des API payantes (Claude, GPT Image). | `poster.py` : envoi YouTube par morceaux reprenables, miniature, liste de lecture. Chapitres horodatés par alignement des mots. |
| HishamKhan1/youtube-automation-pipeline | MIT | 2026-10-22 | Histoires d'horreur longues : idées, contrôle de qualité, révision, voix ElevenLabs (payante), sous-titres au mot près. | Idée du **contrôle de qualité et de la révision** de l'histoire avant la voix. La voix payante ne convient pas à notre budget. |
| jellykovalenko-cpu/free-ai-video-generator | aucune | 2026-10-22 | Script texte, voix `edge-tts`, une image IA par scène (Pollinations), mouvement lent, FFmpeg, sur GitHub Actions. 438 lignes. | **Forme la plus proche de notre architecture** de départ. Une seule image fixe par scène, pas de défilement. Pollinations est peu fiable (voir `tests-faisabilite.md`). Pas de licence : refaire, ne pas copier. |
| mightyalok00/autovideo-ai | MIT | 2026-11-09 | Agent autonome avec Ollama local, voix, FFmpeg, SEO. | Peu utile : dépend d'un modèle local (pas de PC allumé). |

Écartés : MoneyPrinterTurbo et dérivés (vidéos courtes seulement, d'après les articles trouvés).

### Ce qu'on en retient

1. **Écrire les histoires à l'avance** et les ranger dans Supabase ou le repo (file d'attente), pour que les rendus ne dépendent pas d'une IA disponible à l'instant T.
2. **Voix `edge-tts`** : trois repos la font tourner sur GitHub Actions d'après leurs README (non vérifié par nous). À tester avec une voix française, à côté de Kokoro.
3. **Rendu long** : voix = horloge maîtresse, segments, `concat -c copy`, cache par hash, reprise après arrêt. Vérifier la taille des fichiers pour tenir dans le disque du runner.
4. **Contrôle de qualité** de l'histoire avant la voix, et chapitres horodatés dans la description YouTube.
5. **Cohérence des personnages** : aucune des sept solutions ne la traite (images stock ou aléatoires). Ce point reste à résoudre avec Kaggle (LoRA, IP-Adapter) ou une autre méthode.

### Procédure YouTube relevée dans yt-autopilot (à vérifier au moment de la faire)

- Vérifier le numéro de téléphone de la chaîne (nécessaire pour les vidéos de plus de 15 minutes et les miniatures personnalisées).
- Projet Google Cloud avec **YouTube Data API v3** (et YouTube Analytics API pour le tableau de bord), identifiants OAuth.
- **Publier l'application** sur l'écran de consentement OAuth, sinon le jeton de rafraîchissement expire au bout de 7 jours.
- Autorisation unique pour obtenir le jeton de rafraîchissement. Leur script demande un ordinateur avec navigateur : depuis un téléphone, la piste à vérifier est l'outil *OAuth Playground* de Google avec ses propres identifiants.

## Recherches restantes (non faites)

1. **Cohérence d'un personnage** d'une image à l'autre (workflows ComfyUI avec LoRA ou IP-Adapter, scripts `diffusers` pour Kaggle).
2. Tableau de bord YouTube Analytics (exemples d'extraction des statistiques vers Supabase).
