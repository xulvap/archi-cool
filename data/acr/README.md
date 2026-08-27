# Base « Architecture contemporaine remarquable » (ACR)

Prépare la prochaine base de lieux pour archi.cool, en plus des 241 Monuments
Historiques actuels — **base séparée pour l'instant, à fusionner dans `data.json`
une fois travaillée proprement** (décision explicite de Paul, 2026-08-04).

## Source

Label « Architecture contemporaine remarquable » (ACR, ex-« Label XXe »),
Ministère de la Culture — la même famille de données Mérimée que la liste des
Monuments Historiques, mais pour des édifices **non protégés au titre des MH**
(complémentaire, pas de doublon possible).

- Jeu de données : https://www.data.gouv.fr/datasets/liste-des-edifices-labellises-architecture-contemporaine-remarquable-acr
- CSV (mis à jour chaque semaine) : `https://www.data.gouv.fr/api/1/datasets/r/80b6ac20-41b1-400c-8860-af201ff7dcb6`
- **1824 lieux** au total, France entière. Grosse majorité 20e siècle (pic
  1950-1970), aligné avec le sujet du site.

## Comment régénérer

```bash
python3 data/acr/build.py
```

Télécharge le CSV source à jour et régénère `data/acr/data-acr.json`. Le CSV
brut (`data/acr/acr-source.csv`, ~6 Mo) n'est pas versionné — seul le JSON
transformé l'est.

## Ce qui est déjà fait (transform mécanique)

Mêmes noms de champs que `data.json` : `ref, nom, nom_officiel, architecte,
commune, dept, region, protection, statut, siecle, annee, decennie, lat, lon,
precision_coord, domaine, styles, proprietaire, proprietaire_detail, lien_pop,
lien_source, historique, image, adresse, code_postal, visite_statut`.

- `architecte` : rôles entre parenthèses retirés ("Dikansky Georges
  (architecte)" → "Dikansky Georges"), ordre Nom Prénom conservé — le
  `formatArchitecte()` déjà dans `index.html` s'en occupe à l'affichage, comme
  pour le jeu de données MH.
- `protection`/`statut` : nouveau libellé "labellisé ACR" — **`statutBadge()`
  dans `index.html` ne connaît que "classé MH"/"inscrit MH" pour l'instant, il
  faudra l'étendre au moment de la fusion.**
- `lien_pop` : même schéma d'URL POP que les notices Mérimée, vérifié
  fonctionnel sur des refs ACR.
- Aucun chevauchement de `ref` avec `data.json` (vérifié).

## Classification des styles — en cours

**5e style ajouté : "Post-modernisme"** (décision prise le 2026-08-04, à
valider avec Paul). La taxonomie à 4 styles a été construite pour les 241 MH,
dont le plus tardif date de 1991 et reste stylistiquement "moderniste" au
sens large (Niemeyer, Le Corbusier tardif). L'ACR va beaucoup plus loin dans
le temps (177 lieux entre 1980 et 2020, ~10 % du jeu) et couvre une vraie
rupture esthétique documentée — réaction historicisante/ludique/colorée au
mouvement moderne, ~1975-1995, figures de proue Ricardo Bofill (Les Espaces
d'Abraxas, Noisy-le-Grand 1982 ; les Arcades du Lac, Saint-Quentin-en-Yvelines
1982) et Christian de Portzamparc en France. Sans ce 5e style, chaque bâtiment
postmoderne de l'ACR serait soit classé "Modernisme" à tort, soit laissé de
côté par défaut. Voir `classify_styles.py` pour les critères de détection.

**Cas limites rencontrés, à trancher avec Paul** (pas classés pour l'instant) :
- **Jean Nouvel** (Palais des Congrès de Tours, 1989-93 ; Maison Dick, 1975) —
  très daté "postmoderne" par la période, mais son vocabulaire est plus
  "high-tech critique" que le postmodernisme historicisant de Bofill. Rentre
  mal dans la définition retenue ci-dessus.
- **Claude Vasconi** (Hôtel de ville, Bourges 1983-92) — même famille de
  génération que Bofill mais idiome différent (verre/métal monumental plutôt
  qu'historicisant).
- **Andrault & Parat** ("immeubles à gradins" GR1/GR2, Dreux 1977) — duo connu
  pour ses ensembles de logements en gradins/ziggourats, entre Brutalisme
  sculptural et esthétique proche de Bofill. Ambigu entre les deux.
- **Pascal Häusermann** ("architecture bulle"/organique, ex. Maison Pasquini
  1967) — un mouvement à part entière (habitat "bulle", coques en béton
  projeté, avec Antti Lovag), qui ne rentre dans aucun des 5 styles actuels.
  À voir si ça vaut un 6e style si plusieurs autres lieux de ce type
  apparaissent dans le reste du jeu.

## Ce qui reste à faire avant fusion (le vrai travail)

1. **`styles` (le plus gros chantier, en cours)** — méthode : un script
   (`acr/classify_styles.py`) classe automatiquement les cas à signal fort
   (architecte déjà classé dans `data.json`, vocabulaire explicite type "art
   déco"/"brutaliste" dans la notice) ; le reste passe par une relecture
   manuelle lieu par lieu (architecte, date, description, parfois recherche
   web ponctuelle pour des architectes/mouvements spécifiques — pas une
   recherche par lieu, ingérable à ce volume). **État au 2026-08-04 : première
   passe complète terminée sur les 1824 lieux — 417 classés**, 239 hors-sujet
   (urbanisme/aménagement, pas des bâtiments), 1168 relus au moins une fois
   mais sans signal assez fort pour classer sans deviner (voir
   `classify_review.md`). Répartition : Modernisme 182, Industriel et
   rationaliste 164, Art Déco 33, Brutalisme 30, Post-modernisme 8. Ce n'est
   pas mécanisable à 100 % — un mauvais style est pire qu'un lieu pas encore
   sur la carte, donc on laisse `styles: []` plutôt que deviner quand le
   signal est faible. Une 2e passe (recherches ponctuelles par architecte
   récurrent, ex. Férid Muchir à Perpignan, Edmond Lay) ferait sûrement
   monter ce chiffre, mais la première passe couvre déjà l'intégralité du jeu.
   Règle sur les nouveaux styles (Paul, 2026-08-04) : on peut en créer, mais
   pas trop — un cas qui ne rentre dans aucun des 5 actuels est mis de côté
   dans `edge_cases.md` (pas classé, pas hors-sujet) plutôt que de créer un
   style à la première occurrence ; on tranche seulement si un vrai groupe se
   dégage, à la fin plutôt qu'au fil de l'eau.
2. **`nom`** — copie brute de `nom_officiel` pour l'instant. Dans `data.json`,
   `nom` est souvent une version raccourcie/désambiguïsée à la main (ex.
   `PA33000142` : nom officiel "Maison de type gratte-ciel" → nom affiché
   "Maison, 14 rue Le Corbusier"). Pas encore fait ici.
3. **Coordonnées manquantes** — 248 lieux (14 %) sans lat/lon dans la source
   (`precision_coord: "manquant"`). Il faudra les géocoder (adresse + commune)
   avant qu'ils puissent apparaître sur la carte.
4. **Photos** — aucune. Même logique que `photos-a-faire.xlsx` à reprendre une
   fois la sélection de lieux arrêtée (inutile de chercher des photos pour des
   lieux qui seront filtrés hors-sujet).
5. **`visite_statut`** — non renseigné, comme pour la majorité du jeu MH à
   l'origine ; recherche au cas par cas plus tard.
6. **`code_postal`** — absent de la source (le CSV n'a que le code INSEE
   commune, différent du code postal). **Fait le 2026-08-05** via
   `scripts/geocode_postal.py` (géocodage inverse) : 1525/1576 lieux avec
   coordonnées ont maintenant un code postal (349/420 parmi les lieux
   classés).
7. **Filtrage de pertinence** — 1824 lieux, c'est large : ça inclut par ex. de
   l'urbanisme/aménagement (lotissements, secteurs urbains) et pas seulement
   des bâtiments isolés. Une passe de tri (garder seulement ce qui correspond
   vraiment aux 4 styles du site) sera nécessaire avant la fusion — probable
   que la classification de style (point 1) fasse ce tri naturellement (pas
   classable = hors-sujet).

## Statut

**Fusion préparée le 2026-08-09, pas encore déployée sur la carte** : les
392 lieux stylés qui avaient aussi des coordonnées sont prêts et marqués
`deja_sur_le_site: true` ici pour ne pas être re-traités, mais restent
dans ce fichier — Paul veut les ajouter à `data/data.json` base par base,
à sa demande, plutôt que tout d'un coup. Le "5e style" Post-modernisme
évoqué ci-dessus a été validé par Paul et ajouté à `index.html` à cette
occasion (indépendamment de la fusion effective des données).

**2e passe de classification (2026-08-18), par recherche web par lieu** —
Paul a demandé de reprendre les ~1400 lieux sans style via des agents en
arrière-plan (un à la fois, contrainte de ressources), lot par lot de
~140 lieux, avec la même méthode stricte que pour les `historique` : un
style n'est retenu que si une source fiable le confirme explicitement
*pour ce bâtiment précis* (citation directe vérifiée, jamais une
extraction WebSearch prise telle quelle — plusieurs agents ont dû
rejeter des résumés WebSearch qui inventaient des styles absents de la
source réelle). Résultat : **672 lieux classés au total** (420 → 672,
+252), dont **642 avec coordonnées** (392 → 642, +250 prêts sur le
fond). Répartition complète : Modernisme 256, Industriel et
rationaliste 178, Art Déco 155, Brutalisme 72, Post-modernisme 18.

En parallèle, **211 lieux supplémentaires** ont été repérés comme
probablement hors-sujet (pas un bâtiment isolé — lotissement, cité,
station de sports d'hiver, ville nouvelle, ouvrage militaire
multi-structures...) mais **pas retirés du jeu** ni marqués comme tels
dans `data-acr.json` : à trancher avec Paul avant tout filtrage
définitif. Le reste (~940 lieux) n'a toujours aucun signal de style
exploitable après cette 2e passe — sources muettes sur le style, ou
vocabulaire hors des 5 catégories (régionalisme, classicisme,
néo-normand, etc.).

**Complétion `historique` (2026-08-26)** — après la passe de classification,
307 lieux se sont retrouvés sans texte `historique`. D'abord tenté via
`enrich-from-pop` (relecture directe de la notice POP officielle) : **0
résultat**, la notice elle-même est vide sur ce champ pour ces 307 lieux
(vérifié à la main, pas un bug d'extraction). Repassé en recherche web
par lieu, mêmes agents/méthode que pour les styles (texte retenu
seulement si une source fiable donne un vrai contenu factuel pour ce
bâtiment précis, jamais deviné) : **231 historiques trouvés et
remplis** sur les 307 (307 → 76 restants, sources réellement
introuvables en ligne pour ces lieux peu documentés). Deux écarts de
données repérés au passage et signalés sans être corrigés
automatiquement : l'Auditorium de Royan (ACR0001551, architecte
probablement Marcel Canellas et non Maillard/Jourdain) et plusieurs
petits écarts de date/nom d'architecte entre le jeu ACR et les sources
trouvées (ex. Clinique Auguste-Lumière Lyon, Stella Matutina
Saint-Cloud) — à vérifier avec Paul avant toute correction.

Restent dans ce fichier, non fusionnés :
- **~940 lieux sans style classé** après deux passes — le vrai chantier
  restant, demanderait une 3e passe encore plus ciblée ou l'acceptation
  qu'une partie du jeu ACR ne sera jamais classable sans deviner.
- **30 lieux stylés mais sans coordonnées** — prêts sur le fond, juste
  besoin d'un géocodage avant de pouvoir apparaître sur la carte.
- **76 lieux sans `historique`** malgré la recherche web — probablement
  non documentés en ligne.
