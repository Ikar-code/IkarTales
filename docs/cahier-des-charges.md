# Cahier des charges : MangaStudio AI (version corrigée)

## 1. Ce qui est réellement validé

- Créer une chaîne YouTube dans le style de Quietly, BorutoManhwa et MangaLab07.
- Reproduire leur méthode de production de vidéos IA.
- Mettre en place un système d'automatisation maximale.
- Automatiser autant que possible la recherche d'histoires, la création, la narration, les illustrations, le montage et la préparation à la publication.
- Privilégier les solutions gratuites au départ (budget strictement 0 €).
- Minimiser au maximum les interventions manuelles.
- Tout dans le cloud : le PC n'est pas toujours allumé, rien ne doit en dépendre.
- Format : vidéos d'au moins 1 h, style manga / manhwa, point de vue du protagoniste.
- Langue : français. Univers : existants.
- Un tableau de bord avec les statistiques YouTube et d'autres.

## 2. Format des vidéos (observé sur les références)

- Choix du 2026-12-01 : les images sont des **pages de BD / manhwa à plusieurs cases** (suite d'images dans une même image), méthode : **page unique** (une image par page avec toutes les cases), choisie le 2026-12-02 après le Test 7.
- Planches de manhwa générées par IA, empilées en une longue bande verticale qui défile au centre d'un écran 16:9, avec des fenêtres de « système » dessinées dans l'image.
- Durées observées : de 1 h à environ 3 h 45, souvent en série (« [1-3] »).
- Titres au gabarit « I Was Ranked LAST in [univers] — Until My System Turned… ».
- Histoire à la première personne : héros réincarné avec un « système », qui connaît l'intrigue d'origine et la modifie ; découpage en arcs.

Les trois chaînes citées dans le cahier des charges n'ont pas encore été analysées (liens à fournir).

## 3. Logiciels

**Propositions uniquement, aucun choix validé.** n8n, Ollama, ComfyUI, Kokoro TTS, FFmpeg, Docker, etc. restent des pistes à étudier. Rien n'est installé automatiquement. Comparaison selon :

- la qualité de production ;
- le niveau d'automatisation ;
- le coût réel ;
- la facilité d'utilisation ;
- la capacité à reproduire le format recherché.

## 4. Architecture et fonctionnement

**À définir ensemble.** Les six agents, le tableau de bord, le bouton de lancement, la publication automatique et toute l'architecture technique restent des idées de conception, pas des décisions validées. Avant toute installation : concevoir le système idéal, comparer les outils, choisir la meilleure combinaison.

La priorité reste l'objectif : une chaîne de production IA aussi automatisée que possible, de qualité comparable aux chaînes de référence, sans dépenser inutilement.

## 5. Prochaines étapes

1. Phase de tests de faisabilité ([tests-faisabilite.md](tests-faisabilite.md)) pour mesurer les vrais quotas gratuits.
2. Analyse du format avec les liens des chaînes de référence.
3. Choix de la combinaison d'outils, puis conception de l'architecture.
