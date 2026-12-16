# Veille freelance

Un robot qui passe deux fois par jour, vers 9 h et 17 h (heure de Paris), sur les plateformes de missions créa. Il range les nouvelles annonces sur une page web et t'envoie une notif récap à chaque passage.

Le robot ne contacte jamais personne et ne se connecte à aucun compte, LinkedIn compris. Les messages, c'est toi.

## Ce qu'il fait à chaque passage

1. Il lit 7 sources :
   - Mission-freelances, qui relaie lui-même LinkedIn, Indeed, France Travail, Free-Work et Collective ;
   - Codeur ;
   - Graphiste.com ;
   - Welcome to the Jungle ;
   - HelloWork ;
   - jobup.ch ;
   - jobs.ch.
2. Il garde les annonces qui contiennent un mot-clé de `config.yml`, puis récupère le texte complet de chacune. Il écarte les annonces de plus de 14 jours, même quand un site les republie comme neuves.
3. Claude Haiku relit chaque nouvelle annonce et décide :
   - si quelqu'un cherche vraiment un créa. Les freelances qui proposent leurs services sont écartés ;
   - s'il cherche **un freelance** ou s'il **recrute** un salarié ;
   - qui publie : agence, start-up, entreprise classique ou autre ;
   - si c'est une pépite 🔥, avec la raison en quelques mots, et un emoji pour l'annonce ;
   - un résumé de 2 lignes.

   Les tournages photo et vidéo sur place ne sont gardés que s'ils sont à Toulouse et alentours (environ 1 h de route). Le montage et le motion à distance sont gardés partout.
4. Il met à jour la page et t'envoie la notif. Les pépites passent en tête.

Sans clé API, le robot fonctionne quand même : il trie alors par mots-clés seulement, sans profils, sans pépites et sans résumés.

## La page

- **À voir** : les annonces que tu n'as pas encore ouvertes. En haut, choisis « Cherchent un freelance » ou « Recrutent », puis filtre par profil.
- **Consultées** : celles que tu as ouvertes ou dont tu as cliqué « Voir l'annonce ».
- **Envoyées** : celles où tu as cliqué « J'ai envoyé un message ».
- **Stats** : annonces trouvées, consultées et messages envoyés, semaine par semaine, plus l'état des sources.

Touche une annonce pour lire son texte sans quitter la page. « Pas pour moi » la retire de ta liste.

Gribouille, la mascotte, réagit à ce que tu fais. Le son se coupe dans la barre de gauche (ordi) ou dans Réglages (téléphone).

## Installation (une seule fois, environ 15 minutes)

1. **La page.**
   - Le dépôt doit être **public** pour que la page soit gratuite : Settings, puis General, tout en bas *Change visibility*.
   - Va dans Settings, puis Pages. Dans « Source », choisis *Deploy from a branch*, puis la branche `main` et le dossier `/docs`. Clique sur Save. L'adresse de la page s'affiche en haut de cet écran après une minute.
2. **Les notifs.**
   - Installe l'app **ntfy** (iPhone ou Android) et abonne-toi à un nom de canal difficile à deviner, par exemple `veille-` suivi de chiffres au hasard.
   - Dans Settings, ouvre *Secrets and variables* puis *Actions*, et clique sur *New repository secret*.
   - Crée le secret `NTFY_TOPIC` et mets ce nom comme valeur.
3. **Le tri Haiku.** Crée une clé API sur platform.claude.com, puis ajoute-la de la même façon dans le secret `ANTHROPIC_API_KEY`. Ne la colle nulle part ailleurs.
4. **Premier passage.** Dans l'onglet Actions, ouvre *Veille freelance* et clique sur *Run workflow*. La page se remplit en 3 à 5 minutes.
5. **Sur la page, bouton Réglages.**
   - Ton prénom, pour le bonjour. Il reste sur ton appareil.
   - La synchro téléphone et ordi, si tu veux retrouver tes « vu » et « envoyé » partout :
     1. Sur GitHub, ouvre les Settings de ton compte, puis *Developer settings*, *Personal access tokens*, *Fine-grained tokens* et *Generate new token*.
     2. Repository access : *Only select repositories*, puis ce dépôt.
     3. Permissions : *Contents*, en *Read and write*. Expiration : 1 an.
     4. Copie le jeton et colle-le dans Réglages, une fois sur chaque appareil.

   Sans jeton, ton suivi reste sur l'appareil où tu l'as fait.

## À savoir sur la confidentialité

Le dépôt est public. Tout le monde peut donc lire :
- les annonces trouvées, qui sont déjà publiques ;
- `config.yml` ;
- `data/suivi.json`, qui liste les annonces que tu as vues, envoyées ou écartées, avec les dates.

Ton prénom, ton jeton et tes clés n'y sont jamais.

## Changer les réglages

Tout est dans `config.yml` : mots-clés, exclusions, recherches, heures des notifs, zone des tournages, durée d'affichage. Ouvre le fichier sur GitHub, clique sur le crayon, modifie, puis enregistre avec *Commit changes*. Le changement compte dès le passage suivant.

Pour changer les heures de passage, modifie `notifications.heures` dans `config.yml` et aussi la ligne `cron` de `.github/workflows/veille.yml`, qui est en heure UTC.

## Ce que ça coûte

- **GitHub :** gratuit, avec un dépôt public.
- **Claude Haiku :** quelques centimes par mois. Le coût du mois en cours est affiché dans l'onglet Stats.

## Si une source tombe en panne

Quand un site change sa mise en page, sa source passe « en panne » dans l'onglet Stats. Après 3 passages ratés, tu reçois une notif. Ouvre alors une session Claude Code sur ce dépôt et demande de réparer la source.

## Si la clé API expire ou n'a plus de crédit

Tu reçois une notif « Clé API à changer » ou « Plus de crédit », une fois par jour au plus. En attendant, le robot continue avec le tri par mots-clés.

- **Clé expirée :** crée une nouvelle clé sur platform.claude.com. Sur GitHub, ouvre Settings, *Secrets and variables*, *Actions*, clique sur le crayon à côté de `ANTHROPIC_API_KEY` et colle la nouvelle clé.
- **Plus de crédit :** recharge quelques euros sur platform.claude.com, rien à changer sur GitHub.
