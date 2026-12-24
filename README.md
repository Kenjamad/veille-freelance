# Veille freelance

Un robot qui passe deux fois par jour, vers 9 h et 17 h (heure de Paris), sur les plateformes de missions créa. Il range les nouvelles annonces sur une page web et t'envoie une notif récap à chaque passage.

Le robot ne contacte jamais personne et ne se connecte à aucun compte, LinkedIn compris. Les messages, c'est toi.

## Ce qu'il fait à chaque passage

1. Il lit 7 sources :
   - Mission-freelances, qui relaie lui-même LinkedIn, Indeed, France Travail, Free-Work et Collective ;
   - Codeur ;
   - Graphiste.com ;
   - Welcome to the Jungle ;
   - jobup.ch ;
   - jobs.ch ;
   - LinkedIn : les posts publics des dernières 24 h, fournis par Apify (voir plus bas).
2. Il garde les annonces qui contiennent un mot-clé de `config.yml`, puis récupère le texte complet de chacune. Il écarte les annonces de plus de 14 jours, même quand un site les republie comme neuves.
3. Claude Haiku relit chaque nouvelle annonce et décide :
   - si quelqu'un cherche vraiment un créa. Les freelances qui proposent leurs services sont écartés ;
   - s'il cherche **un freelance** ou s'il **recrute** un salarié ;
   - qui publie : agence, start-up, entreprise classique ou autre ;
   - si c'est une pépite 🔥, avec la raison en quelques mots, et un emoji pour l'annonce ;
   - un résumé de 2 lignes.

   Les tournages photo et vidéo sur place ne sont gardés que s'ils sont à Toulouse et alentours (environ 1 h de route). Le montage et le motion à distance sont gardés partout.
4. Il met à jour la page et t'envoie la notif. Les pépites passent en tête.

Le lundi matin, il fait en plus une **relecture** (voir plus bas).

Sans clé API, le robot fonctionne quand même : il trie alors par mots-clés seulement, sans profils, sans pépites et sans résumés.

## La page

- **À voir** : les annonces que tu n'as pas encore ouvertes. En haut, choisis « Cherchent un freelance » ou « Recrutent », puis filtre par profil.
- **Consultées** : celles que tu as ouvertes ou dont tu as cliqué « Voir l'annonce ».
- **Envoyées** : celles où tu as cliqué « J'ai envoyé un message ».
- **Stats** : annonces trouvées, consultées et messages envoyés, semaine par semaine, plus l'état des sources.

Touche une annonce pour lire son texte sans quitter la page. « Pas pour moi » la retire de ta liste.

Le bouton **LinkedIn · 24 h**, en haut, ouvre ton tour LinkedIn : une recherche de posts par métier, publiés depuis hier, dans ton propre compte. Chaque recherche faite est cochée pour la journée. Si une recherche ne donne rien sur 24 h, touche « 7 jours ». Les recherches se modifient dans `config.yml`, section 7.

Gribouille, la mascotte, réagit à ce que tu fais. Le son se coupe dans Réglages (la petite roue en haut à droite).

## Installation (une seule fois, environ 15 minutes)

1. **La page.**
   - Le dépôt doit être **public** pour que la page soit gratuite : Settings, puis General, tout en bas *Change visibility*.
   - Va dans Settings, puis Pages. Dans « Source », choisis *Deploy from a branch*, puis la branche `main` et le dossier `/docs`. Clique sur Save. L'adresse de la page s'affiche en haut de cet écran après une minute.
2. **Les notifs.**
   - Installe l'app **ntfy** (iPhone ou Android) et abonne-toi à un nom de canal difficile à deviner, par exemple `veille-` suivi de chiffres au hasard.
   - Dans Settings, ouvre *Secrets and variables* puis *Actions*, et clique sur *New repository secret*.
   - Crée le secret `NTFY_TOPIC` et mets ce nom comme valeur.
3. **Le tri Haiku.** Crée une clé API sur platform.claude.com, puis ajoute-la de la même façon dans le secret `ANTHROPIC_API_KEY`. Ne la colle nulle part ailleurs.
4. **Les posts LinkedIn (facultatif).** Crée un compte gratuit sur console.apify.com, puis une clé dans Settings, *API & Integrations*, et ajoute-la dans le secret `APIFY_TOKEN`. Sans cette clé, le robot lit simplement les autres sources.
5. **Premier passage.** Dans l'onglet Actions, ouvre *Veille freelance* et clique sur *Run workflow*. La page se remplit en 3 à 5 minutes.
6. **Sur la page, bouton Réglages.**
   - Ton prénom, pour le bonjour. Il reste sur ton appareil.
   - La synchro téléphone et ordi, si tu veux retrouver tes « vu » et « envoyé » partout. Sur chaque appareil :
     1. Dans Réglages, ouvre le lien GitHub : le nom, la durée (1 an) et la permission *Contents : Read and write* sont déjà remplis.
     2. Dans *Repository access*, choisis *Only select repositories*, puis ce dépôt.
     3. Clique sur *Generate token*, copie le jeton et colle-le dans Réglages.

   Sans jeton, ton suivi reste sur l'appareil où tu l'as fait. Le jeton expire au bout d'un an : Réglages affiche alors « Jeton refusé », refais les 3 étapes.

## À savoir sur la confidentialité

Le dépôt est public. Tout le monde peut donc lire :
- les annonces trouvées, qui sont déjà publiques ;
- `config.yml` ;
- `data/suivi.json` sur la branche `suivi`, qui liste les annonces que tu as vues, envoyées ou écartées, avec les dates. Il est sur une branche à part pour que chaque clic ne republie pas la page.

Ton prénom, ton jeton et tes clés n'y sont jamais.

## Les posts LinkedIn

À chaque passage, le robot demande à Apify les posts publics des dernières 24 h qui contiennent tes phrases (« cherche un graphiste », etc.). Il n'ouvre pas LinkedIn lui-même et n'utilise aucun compte LinkedIn. Haiku écarte ensuite les freelances qui se présentent, les missions hors de France, Suisse, Belgique et Luxembourg, et les pages qui cachent le client.

- **Coût** : 0,0007 $ par post reçu, pris sur les 5 $ offerts chaque mois par Apify. Quand ils sont épuisés, cette source s'arrête jusqu'au mois suivant, sans rien facturer.
- **Réglages** : les recherches, les pages à ignorer et l'interrupteur `actif` sont dans `config.yml`, section 8.
- **Vie privée** : le nom des personnes qui publient, leur e-mail et leur téléphone ne sont pas enregistrés. Le lien « Voir l'annonce » mène au post.
- **Si la source tombe en panne** : tu reçois une notif après 3 échecs. Le plus souvent, la clé Apify a expiré : crée-en une nouvelle et remplace le secret `APIFY_TOKEN`.

## La relecture du lundi

Chaque lundi au passage de 9 h, Claude Opus, un modèle plus fort que Haiku, relit les annonces gardées dans la semaine :
- il retire celles qui n'auraient pas dû passer et les doublons (la même mission publiée sur plusieurs sites) ;
- il corrige les étiquettes « freelance / recrutement » et les profils ;
- il tient une liste de 12 règles au plus, que Haiku applique ensuite. Il tient compte des annonces que tu écartes avec « Pas pour moi ».

Le bilan est dans l'onglet Stats, avec les annonces retirées et les règles apprises. Les règles sont dans `data/lecons.json` : tu peux en supprimer une sur GitHub si elle ne te va pas.

Pour lancer une relecture tout de suite : onglet Actions, *Veille freelance*, *Run workflow*, coche la case « Relire seulement », puis *Run workflow*. Elle ne fait pas de nouveau passage et n'envoie pas de notif.

## Changer les réglages

Tout est dans `config.yml` : mots-clés, exclusions, recherches, heures des notifs, zone des tournages, durée d'affichage. Ouvre le fichier sur GitHub, clique sur le crayon, modifie, puis enregistre avec *Commit changes*. Le changement compte dès le passage suivant.

Pour changer les heures de passage, modifie `passages` dans `config.yml` (et les heures de `declencheur-google.gs`). Les heures des notifs sont juste en dessous.

Pour visiter les sites le moins possible, le robot s'arrête dès qu'il retombe sur des annonces déjà lues. Il ne lit les sites d'offres d'emploi et les catégories de Graphiste.com qu'une fois par jour.

## Ce que ça coûte

- **GitHub :** gratuit, avec un dépôt public.
- **Claude Haiku :** quelques dizaines de centimes par mois.
- **La relecture du lundi :** environ 30 centimes par relecture, soit un peu plus de 1 € par mois.

Le coût du mois en cours est affiché dans l'onglet Stats. Rien de tout ça ne passe par ton abonnement Claude : c'est le crédit de ta clé API.

## Si une source tombe en panne

Quand un site change sa mise en page, sa source passe « en panne » dans l'onglet Stats. Après 3 passages ratés, tu reçois une notif. Ouvre alors une session Claude Code sur ce dépôt et demande de réparer la source.

## Si la clé API expire ou n'a plus de crédit

Tu reçois une notif « Clé API à changer » ou « Plus de crédit », une fois par jour au plus. En attendant, le robot continue avec le tri par mots-clés.

- **Clé expirée :** crée une nouvelle clé sur platform.claude.com. Sur GitHub, ouvre Settings, *Secrets and variables*, *Actions*, clique sur le crayon à côté de `ANTHROPIC_API_KEY` et colle la nouvelle clé.
- **Plus de crédit :** recharge quelques euros sur platform.claude.com, rien à changer sur GitHub.

## Si les passages arrivent en retard

GitHub lance les tâches programmées quand il a de la place, parfois avec des heures de retard. Deux choses compensent :

1. Un lancement qui arrive jusqu'à 3 h en avance attend l'heure (`creneaux.py`). Un lancement en retard passe tout de suite.
2. Le plus fiable : `declencheur-google.gs` réveille le robot chaque jour depuis ton compte Google. Les 3 étapes sont en haut du fichier.

HelloWork n'est plus lu : le site interdit sa page de recherche aux robots et bloque les visites automatiques. Crée une alerte e-mail sur leur site si tu veux suivre leurs annonces.
