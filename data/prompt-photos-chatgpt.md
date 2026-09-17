# Prompt à coller dans ChatGPT Plus (avec le fichier Excel en pièce jointe)

Contexte pour toi (Paul), pas à coller : ce prompt traite les lieux **par lot**
(15-20 lignes à la fois) car la génération d'image est lourde — ne demande pas
les 241 d'un coup. Colle le prompt une première fois avec le fichier joint,
laisse ChatGPT traiter le premier lot, puis dis-lui "continue avec le lot
suivant" pour enchaîner.

---

## Prompt

Tu m'aides à constituer une photothèque pour **archi.cool**, un site de
patrimoine architectural français (mouvement moderne, brutalisme, Art Déco,
architecture industrielle, post-modernisme). Le fichier Excel joint liste des
bâtiments réels et protégés (Monuments Historiques), avec pour chacun : sa
référence Mérimée, son nom, son nom officiel, son adresse, sa commune, son
département, son ou ses architectes, son année de construction, son style, et
le lien vers sa notice officielle sur pop.culture.gouv.fr.

**Objectif : pour chaque lieu, produire une image qui montre fidèlement à
quoi ressemble vraiment ce bâtiment**, au format photo (pas un dessin, pas un
rendu stylisé), utilisable sur le site sans problème de droits d'auteur.

### Méthode, lieu par lieu

1. **Identifie le bâtiment avec certitude** en croisant tous les champs
   fournis (nom, adresse, commune, architecte, année) — beaucoup de noms sont
   génériques ("Villa", "Maison", "Église Saint-Pierre", "Hôtel de Ville"...)
   et existent dans plusieurs villes différentes. Utilise le lien de la
   notice officielle (pop.culture.gouv.fr) comme référence de vérité, et
   confirme si possible avec au moins une autre source (Wikipédia, un site
   de patrimoine régional, une notice d'inventaire).
2. **Cherche une vraie photo de référence** de ce bâtiment précis sur le web
   (recherche d'images), pour voir concrètement à quoi il ressemble
   aujourd'hui (façade, matériaux, couleurs, environnement).
3. **Si tu ne trouves aucune photo fiable, ou si tu n'es pas sûr à 100 %
   d'avoir le bon bâtiment** (nom trop générique, aucune source ne confirme
   l'adresse/la commune) : **n'invente rien**. Note le lieu comme "non
   trouvé" dans le récapitulatif et passe au suivant. Une mauvaise photo
   (mauvais bâtiment) est pire que pas de photo du tout.
4. **Une fois le bâtiment identifié avec confiance, génère une nouvelle
   image** (avec ton outil de génération d'image) qui représente fidèlement
   ce bâtiment réel, en t'appuyant sur la photo de référence trouvée à
   l'étape 2 : même architecture, mêmes proportions, mêmes matériaux et
   couleurs, même contexte (rue, végétation, ciel...). **Ne te contente
   jamais de télécharger/recadrer la photo trouvée telle quelle** — il faut
   une image régénérée par toi, un rendu photoréaliste original inspiré de
   la réalité, pas une reproduction de la photo d'un tiers. C'est ce qui la
   rend utilisable sans souci de droits d'auteur.
   - Style : rendu photographique réaliste (pas d'aquarelle, pas de dessin,
     pas de style "carte postale" ou artistique) — l'idée est qu'on croie
     voir une vraie photo du bâtiment.
   - Cadrage : plan large montrant le bâtiment dans son ensemble (façade
     principale visible), format paysage.
   - **Format : 16:9 exactement** (par exemple 1600×900 ou 1920×1080) — c'est
     le format utilisé dans le carrousel de l'app, une image dans un autre
     ratio sera recadrée ou déformée.
5. **Nomme le fichier exactement avec la référence** de la colonne
   "Référence" du tableau, en minuscules ou majuscules identiques à
   l'original, suivi de `.jpg` — par exemple `PA33000191.jpg`. Pas de texte
   ajouté dans le nom, pas d'espace.

### À la fin de chaque lot

Donne-moi un petit tableau récapitulatif : référence, statut (généré /
non trouvé), et la source (URL) de la photo de référence utilisée si tu en
as trouvé une. Ça me permettra de vérifier après coup.

### Rythme

Traite 15 à 20 lieux par message (pas plus), dans l'ordre du tableau, en
commençant par la première ligne non encore traitée. Je te dirai "continue"
pour passer au lot suivant.

---

## Après la génération (pour toi, Paul)

Télécharge toutes les images générées dans un nouveau dossier
`~/Downloads/archi-cool-photos-reelles/` (bien distinct de
`archi-cool-photos/`, qui sert aux illustrations dessinées) et dis-moi de les
intégrer — je m'occuperai de les relier aux fiches. Il faudra aussi que je
prépare le carrousel (illustration + photo au scroll) côté site, ce qu'on
n'a pas encore fait : je le ferai une fois qu'on aura de vraies photos à
tester dessus.
