# Tests de faisabilité

Quatre petits tests indépendants pour mesurer les vrais quotas gratuits avant de construire le pipeline. Chacun est un workflow GitHub Actions qu'on lance **à la main** (rien ne tourne tout seul).

## Lancer un test (depuis le téléphone ou l'ordinateur)

1. Ouvre le repo sur GitHub, onglet **Actions**.
2. Choisis le workflow dans la liste à gauche (Test 1 à Test 4).
3. **Run workflow**, remplis les options si besoin, valide.
4. À la fin, ouvre l'exécution : le journal donne le résumé, et les fichiers produits sont dans **Artifacts** (images, audio, textes, rapports JSON).

## Clés à préparer (Settings → Secrets and variables → Actions → New repository secret)

| Test | Secrets | Où les obtenir |
|---|---|---|
| 1. Images | `CF_ACCOUNT_ID`, `CF_API_TOKEN` | Compte Cloudflare gratuit. L'identifiant de compte est visible dans le tableau de bord. Le jeton se crée dans *My Profile → API Tokens* avec la permission **Workers AI**. |
| 2. Voix | aucun | |
| 3. Script | `GEMINI_API_KEY` | Google AI Studio (aistudio.google.com), *Get API key*. |
| 4. YouTube | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | Projet Google Cloud avec l'API *YouTube Data API v3* activée, identifiants OAuth, puis un jeton de rafraîchissement pour la chaîne. Étape la plus longue : à faire ensemble. |

Le dépôt est public : ne mets jamais de clé dans un fichier, uniquement dans les secrets.

## Ce que chaque test mesure

1. **Images (Cloudflare, FLUX.1 schnell)** : combien d'images passent avant la limite quotidienne, temps par image. Compare ensuite avec l'utilisation de « neurons » dans le tableau de bord Cloudflare pour obtenir le coût réel par image (estimation de départ : 170 à 230 images par jour avec 4 étapes).
2. **Voix (Kokoro, CPU)** : vitesse (rapport calcul/audio) et qualité de la voix française à l'écoute. Le rapport donne une estimation du temps de calcul pour 1 h et 3 h de narration.
3. **Script (Gemini)** : une « bible » puis plusieurs morceaux qui s'enchaînent en français à la première personne. Mesure : mots obtenus par rapport aux mots demandés, erreurs de quota, durée. Si le modèle par défaut n'existe plus, change l'option *modèle*.
4. **Envoi YouTube** : une vidéo de 10 secondes envoyée en **privé** par l'API. Dit si l'envoi passe, et le statut obtenu. À supprimer ensuite dans YouTube Studio.

## Ce qui n'a pas pu être exécuté ici

Les scripts ont été écrits et vérifiés pour la syntaxe, mais **pas lancés** : ils ont besoin de tes clés. Les premiers lancements peuvent révéler des ajustements (nom de modèle, paramètres de l'API).

## Étape suivante

Selon les résultats : choix entre Cloudflare et Kaggle pour les images, entre Gemini et Groq pour les scripts, puis conception du pipeline complet.
