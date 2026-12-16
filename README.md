# Veille freelance

Un robot qui passe chaque jour vers 7 h et 18 h sur les plateformes de missions créa. Il affiche les nouvelles annonces sur une page web et t'envoie une notif.

## Ce qu'il fait à chaque passage

1. Il lit 7 sources :
   - Mission-freelances, qui relaie lui-même LinkedIn, Indeed, France Travail, Free-Work et Collective ;
   - Codeur ;
   - Graphiste.com ;
   - Welcome to the Jungle ;
   - HelloWork ;
   - jobup.ch ;
   - jobs.ch.
2. Il garde les annonces qui contiennent un mot-clé de `config.yml`.
3. Claude Haiku relit chaque nouvelle annonce et répond à quatre questions :
   - Est-ce que quelqu'un cherche vraiment un freelance créa ?
   - Pour quelle compétence ?
   - Est-ce une 🔥 ?
   - Quel résumé en une ligne ?
4. Il met à jour la page et t'envoie une notif récap.

Le robot ne contacte jamais personne et ne se connecte à aucun compte, LinkedIn compris.

## Installation (une seule fois, environ 10 minutes)

1. **La page.** Va dans Settings, puis Pages. Dans « Source », choisis *Deploy from a branch*, puis la branche `main` et le dossier `/docs`. Clique sur Save. L'adresse de la page s'affiche en haut de cet écran.
2. **Les notifs.**
   - Installe l'app **ntfy** (iPhone ou Android) et abonne-toi à un nom de canal difficile à deviner, par exemple `veille-` suivi de chiffres au hasard.
   - Dans Settings, ouvre *Secrets and variables* puis *Actions*, et clique sur *New repository secret*.
   - Crée le secret `NTFY_TOPIC` et mets ce nom comme valeur.
3. **Le tri Haiku.** Crée une clé API sur platform.claude.com, puis ajoute-la de la même façon dans le secret `ANTHROPIC_API_KEY`.
4. **Premier passage.** Dans l'onglet Actions, ouvre *Veille freelance* et clique sur *Run workflow*. La page se remplit en environ 3 minutes.

Sans la clé API, le robot fonctionne quand même : il trie alors par mots-clés seulement.

## Changer les réglages

Tout est dans `config.yml` : mots-clés, exclusions, recherches, notifs et durée d'affichage. Ouvre le fichier sur GitHub, clique sur le crayon, modifie, puis enregistre avec *Commit changes*. Le changement compte dès le passage suivant.

## Ce que ça coûte

- **GitHub :** gratuit, avec un dépôt public.
- **Claude Haiku :** quelques centimes par mois. Le coût du mois en cours est affiché en bas de la page.

## Si une source tombe en panne

Quand un site change sa mise en page, sa source passe « en panne » sur la page. Après 3 passages ratés, tu reçois une notif. Ouvre alors une session Claude Code sur ce dépôt et demande de réparer la source.
