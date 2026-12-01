# Tests de faisabilité

Sept petits tests indépendants pour mesurer les vrais quotas gratuits avant de construire le pipeline. Chacun est un workflow GitHub Actions qu'on lance **à la main** (rien ne tourne tout seul).

## Lancer un test (depuis le téléphone ou l'ordinateur)

1. Ouvre le repo sur GitHub, onglet **Actions**.
2. Choisis le workflow dans la liste à gauche (Test 1 à Test 7).
3. **Run workflow**, remplis les options si besoin, valide.
4. À la fin, ouvre l'exécution : le journal donne le résumé, et les fichiers produits sont dans **Artifacts** (images, audio, textes, rapports JSON).

## Clés à préparer (Settings → Secrets and variables → Actions → New repository secret)

| Test | Secrets | Où les obtenir |
|---|---|---|
| 1. Images | `CF_ACCOUNT_ID`, `CF_API_TOKEN` | Compte Cloudflare gratuit. L'identifiant de compte est visible dans le tableau de bord. Le jeton se crée dans *My Profile → API Tokens* avec la permission **Workers AI**. |
| 6. Images anime | `CF_ACCOUNT_ID`, `CF_API_TOKEN` | Les mêmes que le Test 1. |
| 7. Pages de manhwa | `CF_ACCOUNT_ID`, `CF_API_TOKEN` | Les mêmes que le Test 1. |
| 2. Voix Kokoro | aucun | |
| 5. Voix Edge | aucun | |
| 3. Script | `GEMINI_API_KEY` | Google AI Studio (aistudio.google.com), *Get API key*. |
| 4. YouTube | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | Projet Google Cloud avec l'API *YouTube Data API v3* activée, identifiants OAuth, puis un jeton de rafraîchissement pour la chaîne. Étape la plus longue : à faire ensemble. |

Le dépôt est public : ne mets jamais de clé dans un fichier, uniquement dans les secrets.

## Ce que chaque test mesure

1. **Images (Cloudflare, FLUX.1 schnell)** : combien d'images passent avant la limite quotidienne, temps par image. Compare ensuite avec l'utilisation de « neurons » dans le tableau de bord Cloudflare pour obtenir le coût réel par image (estimation de départ : 170 à 230 images par jour avec 4 étapes).
2. **Voix (Kokoro, CPU)** : vitesse (rapport calcul/audio) et qualité de la voix française à l'écoute. Le rapport donne une estimation du temps de calcul pour 1 h et 3 h de narration.
3. **Script (Gemini)** : une « bible » puis plusieurs morceaux qui s'enchaînent en français à la première personne. Mesure : mots obtenus par rapport aux mots demandés, erreurs de quota, durée. Si le modèle par défaut n'existe plus, change l'option *modèle*.
4. **Envoi YouTube** : une vidéo de 10 secondes envoyée en **privé** par l'API. Dit si l'envoi passe, et le statut obtenu. À supprimer ensuite dans YouTube Studio.
5. **Voix Edge TTS (français)** : service gratuit et non officiel de Microsoft. Le test envoie 20 paragraphes en requêtes séparées (environ 10 minutes d'audio) avec deux voix françaises, et mesure : si GitHub Actions est bloqué ou non, le nombre d'erreurs, la vitesse, et le type de repères de temps reçus (mot par mot ou par phrase, utile pour les sous-titres). À écouter à côté du Test 2 (Kokoro) pour choisir la voix. Note : `edge-tts` 7.x envoie par défaut des repères par phrase, le script demande explicitement les repères par mot.

6. **Images anime (style et personnage fixes)** : suite du Test 1. Le Test 1 a donné des images propres mais de cinq styles différents, avec un héros différent à chaque image (prompts indépendants). Ici, les 10 prompts de la séquence partagent le même bloc de style anime (shonen, sans joues rosées) et les mêmes fiches de personnages : un héros (carrure solide, cheveux noirs ondulés rabattus sur le côté, barbe courte, peau mate) et un rival (mince, cheveux noirs bouclés et volumineux, fine moustache) qui apparaît dans 3 scènes. Les fiches décrivent des traits génériques inspirés de photos de référence ; aucune photo ni aucun nom n'est dans le dépôt public. FLUX.1 schnell ne prend que du texte, donc il suit la description sans copier un visage. Seules la scène et la lumière changent. Mesure : à l'oeil, le héros reste-t-il reconnaissable d'une image à l'autre, et le style reste-t-il stable ? Coût en neurons identique au Test 1 (environ 69 par image). Le prompt de chaque image est enregistré dans `images_anime_rapport.json`. Les images sont carrées (1024×1024) : le format n'est pas réglable avec ce modèle.
7. **Pages de manhwa (plusieurs cases dans une même image)** : suite du Test 6, pour le format voulu (une suite d'images dans une seule image, comme une page de BD ou de webtoon). Comme le modèle ne sort que des images carrées (seuls `prompt` et `steps` sont documentés par Cloudflare), le test compare deux méthodes avec les mêmes scènes, le même style et les mêmes fiches de personnages que le Test 6 :
   - **Assemblage** : une image par case, recadrée à un format différent (large, carré, légèrement large) puis empilée en une longue bande verticale avec des marges. Une page de 5 cases fait 1080×4187 px. C'est cette bande qui défilera dans la vidéo.
   - **Page unique** : une seule requête qui demande au modèle de dessiner la page entière avec 4 cases. Moins cher (1 image par page) mais chaque case est petite et la mise en page est aléatoire.
   Les valeurs par défaut produisent 2 pages de chaque méthode, soit 12 images (environ 830 neurons sur 10 000 par jour). Mesure : à l'oeil, quelle méthode donne la page la plus lisible, et le héros reste-t-il reconnaissable d'une case à l'autre ? La logique d'assemblage a été vérifiée avec de fausses images ; le rendu réel du modèle n'a pas pu être testé ici.

## Ce qui n'a pas pu être exécuté ici

Les scripts ont été écrits et vérifiés pour la syntaxe, mais **pas lancés** : ils ont besoin de tes clés. Les premiers lancements peuvent révéler des ajustements (nom de modèle, paramètres de l'API).

Pour le Test 5, j'ai vérifié que la bibliothèque `edge-tts` (version 7.4.2) accepte bien les paramètres utilisés, et j'ai essayé un appel réel : l'environnement où j'ai écrit le test ne peut pas joindre le service de Microsoft (réseau restreint), donc **le service lui-même n'est pas testé**. Le script, lui, gère correctement l'échec (il le consigne dans le rapport et s'arrête avec une erreur).

## Étape suivante

Selon les résultats : choix entre Cloudflare et Kaggle pour les images, entre Gemini et Groq pour les scripts, puis conception du pipeline complet.
