# Décisions et risques

## Journal

- **2026-12-01** : cahier des charges corrigé (voir [cahier-des-charges.md](cahier-des-charges.md)). Seules les décisions listées en section 1 sont validées.
- **2026-12-01** : direction « tout dans le cloud » validée, avec un dépôt GitHub public (clés dans les secrets).
- **2026-12-01** : langue = français ; univers = existants ; tout ce qui concerne le projet va dans ce repo.
- **2026-12-01** : cadence de départ voulue = 1 vidéo par jour ; cadence prudente proposée = 3 à 4 vidéos d'1 h par semaine au début.

- **2026-12-01 (soir)** : format des images = **pages de BD / manhwa avec plusieurs cases dans une même image** (« une suite d'images sur une même image »), la méthode étant laissée à Claude. Contrainte : le modèle Cloudflare ne sort que des images carrées. Test 7 pour comparer l'assemblage case par case (recommandé : plus de contrôle, cases plus grandes, même personnage mieux tenu par les fiches) et la page unique générée d'un coup. Choix final après les résultats.

- **2026-12-02** : format des images = **page unique** (une seule image générée avec toutes les cases de la page), choix de Lucas après avoir vu les résultats du Test 7. Prochaine étape voulue : vérifier que toute la chaîne marche en un seul essai (Test 8).

## Risques connus

- **Droits d'auteur (choix assumé).** Les univers existants sont protégés : risque de réclamations, de refus de monétisation, voire de sanctions sur la chaîne. À traiter plus tard (par exemple transformer assez l'histoire, éviter les noms et visuels exacts, ou passer à un univers original si les premiers retours sont mauvais).
- **Contenu produit en masse.** YouTube a durci ses règles sur les contenus répétitifs automatisés : à vérifier avant de viser la monétisation.
- **Quotas gratuits.** Une vidéo de 3 h par jour dépassera probablement les quotas gratuits (images surtout). D'où les tests de faisabilité.
- **API YouTube.** Quota par projet (100 envois par jour par défaut). Les sources se contredisent sur la restriction « privé » des projets non audités : à tester. Un compte non vérifié par téléphone ne peut pas publier de vidéos de plus de 15 minutes (à vérifier).
- **Cohérence d'une histoire d'1 h et plus.** Prévoir une « bible » de l'histoire en base et une écriture par morceaux.
- **Français et Kokoro.** La qualité de la voix française de Kokoro est à écouter : le benchmark trouvé ne couvre qu'une voix anglaise.
- **Configuration manuelle unique** au départ : comptes, clés d'API, autorisation YouTube.
