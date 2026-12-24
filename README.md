# Veille freelance

Un robot qui passe deux fois par jour, vers 9 h et 17 h (heure de Paris), sur les plateformes de missions créa. Il range les nouvelles annonces sur une page web et t'envoie une notif récap à chaque passage.

Le robot ne contacte jamais personne et ne se connecte à aucun compte, LinkedIn compris. Les messages, c'est toi.

## Ce qu'il fait à chaque passage

1. Il lit 5 sources :
   - Mission-freelances, qui relaie lui-même LinkedIn, Indeed, France Travail, Free-Work et Collective ;
   - Codeur et Graphiste.com, par leurs flux officiels (RSS et Atom) ;
   - Welcome to the Jungle ;
   - LinkedIn : les posts publics des dernières 24 h, fournis par Apify (voir plus bas).
2. Il garde les annonces qui contiennent un mot-clé de `config.yml`, puis récupère le texte complet de chacune. Il écarte les annonces de plus de 14 jours, même quand un site les republie comme neuves.
3. Claude Haiku relit chaque nouvelle annonce et décide :
   - si quelqu'un cherche vraiment un créa. Les freelances qui proposent leurs services sont écartés ;
   - s'il cherche **un freelance** ou s'il **recrute** un salarié ;
   - qui publie : agence, start-up, entreprise classique ou autre ;
   - si c'est une pépite 🔥, avec la raison en quelques mots, et un emoji pour l'annonce ;
   - un résumé de 2 lignes ;
   - où est le client et où toi tu dois travailler (à distance, hybride, sur place) ;
   - quatre des notes qui composent la **note sur 100** (voir plus bas) ;
   - pour une annonce écartée, la raison, et s'il a hésité.

   Les tournages photo et vidéo sur place ne sont gardés que s'ils sont à Toulouse et alentours (environ 1 h de route). Le montage et le motion à distance sont gardés partout.
4. Une fois par jour, il lit aussi les **appels d'offres publics** (voir plus bas).
5. Il met à jour la page et t'envoie la notif. Les pépites passent en tête.

Le lundi matin, il fait en plus une **relecture** (voir plus bas).

Sans clé API, le robot fonctionne quand même : il trie alors par mots-clés seulement, sans profils, sans pépites et sans résumés.

## La page

- **À voir** : les annonces que tu n'as pas encore ouvertes. En haut, choisis « Cherchent un freelance » ou « Recrutent », puis filtre par profil. Les annonces freelance sont rangées par note : « À contacter en premier » (65 et plus), « À regarder » (50 à 64), puis « Bas de pile », replié. Le bouton « Tri » les remet par date. Trois filtres en plus : « Candidature gratuite », « À distance », « Suisse ».
- **À voir, côté Appels d'offres** : les marchés publics ouverts en France et en Suisse (voir plus bas).
- **Consultées** : celles que tu as ouvertes ou dont tu as cliqué « Voir l'annonce ».
- **Envoyées** : celles où tu as cliqué « J'ai envoyé un message ».
- **Stats** : annonces trouvées, consultées et messages envoyés, semaine par semaine, plus l'état des sources, ce que devient chaque annonce lue et le journal des annonces écartées.

Touche une annonce pour lire son texte sans quitter la page. « Pas pour moi » la retire de ta liste.

Le bouton **LinkedIn · 24 h**, en haut, ouvre ton tour LinkedIn : une recherche de posts par métier, publiés depuis hier, dans ton propre compte. Chaque recherche faite est cochée pour la journée. Si une recherche ne donne rien sur 24 h, touche « 7 jours ». Les recherches se modifient dans `config.yml`, section 7.

Gribouille, la mascotte, réagit à ce que tu fais. Le son se coupe dans Réglages (la petite roue en haut à droite).

## La note sur 100

| Critère | Points | Qui la donne |
|---|---|---|
| Compétences : proche ou loin de ton portfolio | 25 | Claude |
| Récurrence : longue durée ou livrable unique | 20 | Claude |
| Budget : 10 si l'annonce ne dit rien, donc sans pénalité | 20 | Claude |
| Client : agence, marque, particulier… | 15 | Claude |
| Lieu : 10 à distance ou près de Toulouse, moins en hybride ou sur place | 10 | règle fixe |
| Contact : 10 en direct, 8 si c'est gratuit, 6 si on ne sait pas, 2 avec un abonnement | 10 | règle fixe |

Si l'annonce demande l'allemand, la note est plafonnée à 45. Si tu t'abonnes à un site (Codeur, Graphiste.com…), ajoute son nom dans `config.yml`, section 9 : ses annonces remontent au passage suivant.

## Les appels d'offres publics

Une fois par jour, le robot lit les deux portails officiels, par leurs accès publics, sans compte ni clé :
- **BOAMP** (France) : les avis dont l'objet contient un de tes mots, ou classés dans un des codes de `config.yml`, section 10 ;
- **Simap** (Suisse) : les mêmes codes. L'avis est lu en français quand il existe.

Claude Haiku lit chaque nouvel avis une seule fois et le range :
- **À ta taille** : surtout de la création, une personne seule peut tenir le marché ;
- **À étudier** : il faut un partenaire, ou un seul des lots est pour toi ;
- **Plutôt pour une équipe** : replié, avec tout en bas les avis où l'allemand est exigé ;
- **Écartés** : impression seule, achat d'espaces, fourniture… La raison est écrite, et « Garder » rattrape une erreur.

« Garder » épingle un avis en haut de la vue, « Pas pour moi » l'enlève. Les deux suivent la synchro. Un avis disparaît à sa date limite, passe dans les écartés s'il est annulé, et porte ⚠️ s'il a été rectifié. Les montants et la taille viennent d'une lecture automatique : vérifie toujours l'avis officiel avant de te lancer. Le robot ne dépose jamais de dossier.

La notif ajoute une ligne 📑 quand un nouvel avis est à ta portée. Pour tout arrêter : `actif: false` dans `config.yml`, section 10.

## Les agences

L'onglet **Agences** réunit les agences, studios et sociétés de production vus dans tes annonces. Quand une annonce parle d'une agence, Claude Haiku la lit une fois et relève son nom, sa ville et ce qu'elle cherche. Un nom qui n'est pas écrit dans l'annonce n'est jamais gardé.

- **Prennent des freelances** : elles ont publié une mission.
- **Recrutent** : elles ont un poste salarié ouvert, un bon moment pour proposer un renfort.
- **À relancer** : tu les as contactées il y a une semaine ou plus.
- **Déjà contactées** : « Je l'ai contactée » les range ici. Un message envoyé sur une de leurs annonces compte aussi.

Le robot n'écrit jamais à une agence. « Chercher son site » ouvre une recherche Google avec son nom, rien de plus. Tes choix suivent la synchro. Une agence reste un an après sa dernière annonce, et plus longtemps si tu l'as contactée.

## Une mission publiée sur plusieurs sites

Quand la même mission est publiée à plusieurs endroits, tu n'as qu'une fiche, avec l'étiquette « Sur 2 sites ». Elle liste tous les chemins pour répondre, le moins cher en premier.

- Le robot repère les annonces qui se ressemblent, et Claude Haiku dit une seule fois si c'est la même mission. Dans le doute, il les laisse séparées.
- Ce que tu fais sur une fiche vaut pour toutes ses parutions. Si la même mission revient sur un autre site, elle ne repasse pas dans « À voir » et ne déclenche pas de notification.
- Aucune annonce n'est supprimée. Si deux missions différentes ont été réunies, « Séparer » leur rend chacune leur fiche, pour de bon.

## Les annonces écartées

Le robot garde pendant 30 jours tout ce qu'il n'a pas retenu, avec la raison (`docs/rejets.json`). C'est dans l'onglet Stats :
- **À relire** : Claude a hésité ;
- **Écartées par Claude** : le tri de chaque passage et la relecture du lundi ;
- **Toutes** : avec, en plus, celles sans mot-clé, les stages et les castings.

« Récupérer » remet l'annonce tout en haut de la page. Si la synchro est active, le robot ajoute son texte, sa note et un brouillon au passage suivant, et la relecture du lundi en tient compte pour corriger le tri.

Juste au-dessus, « Contrôle des sources » montre, pour chaque site, combien d'annonces ont été lues, gardées ou écartées, et le dernier passage réussi. Les chiffres sont dans `data/controle.json`.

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
- les annonces trouvées et les annonces écartées, qui sont déjà publiques. Pour un post LinkedIn écarté, seul un résumé sans nom est gardé ;
- `config.yml` ;
- `data/suivi.json` sur la branche `suivi`, qui liste les annonces que tu as vues, envoyées ou écartées et les agences que tu as contactées, avec les dates. Il est sur une branche à part pour que chaque clic ne republie pas la page.

Ton prénom, ton jeton et tes clés n'y sont jamais.

## Les posts LinkedIn

À chaque passage, le robot demande à Apify les posts publics des dernières 24 h qui contiennent tes phrases : « cherche un graphiste », mais aussi « recherchons », « recrute » avec freelance, les appels à portfolios et les appels aux créatifs. Il n'ouvre pas LinkedIn lui-même et n'utilise aucun compte LinkedIn. Haiku écarte ensuite les freelances qui se présentent, le travail bénévole ou payé en visibilité, les missions hors de France, Suisse, Belgique et Luxembourg, et les pages qui cachent le client.

- **Coût** : 0,0007 $ par post reçu, pris sur les 5 $ offerts chaque mois par Apify. Quand ils sont épuisés, cette source s'arrête jusqu'au mois suivant, sans rien facturer.
- **Réglages** : les recherches, les pages à ignorer et l'interrupteur `actif` sont dans `config.yml`, section 8. Les phrases déjà essayées sans résultat y sont notées.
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

Tout est dans `config.yml` : mots-clés, exclusions, recherches, heures des notifs, zone des tournages, durée d'affichage, coût pour répondre et abonnements. Ouvre le fichier sur GitHub, clique sur le crayon, modifie, puis enregistre avec *Commit changes*. Le changement compte dès le passage suivant.

Pour changer les heures de passage, modifie `passages` dans `config.yml` (et les heures de `declencheur-google.gs`). Les heures des notifs sont juste en dessous.

Pour visiter les sites le moins possible, le robot s'arrête dès qu'il retombe sur des annonces déjà lues. Il ne lit Welcome to the Jungle qu'une fois par jour.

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
