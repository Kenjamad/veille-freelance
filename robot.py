#!/usr/bin/env python3
"""Robot de veille freelance.

À chaque passage : lit les plateformes, garde les annonces qui contiennent
un mot-clé de config.yml, les fait trier par Claude Haiku (si une clé API
est fournie), met à jour la page docs/index.html et envoie une notif ntfy.
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote, quote_plus

import requests
import yaml
from bs4 import BeautifulSoup

RACINE = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((RACINE / "config.yml").read_text(encoding="utf-8"))
DATA = RACINE / "data"
DOCS = RACINE / "docs"
MAINTENANT = dt.datetime.now(dt.timezone.utc)
PAGE_URL = os.environ.get("PAGE_URL", "")
MODELE = "claude-haiku-5-5"
PRIX_ENTREE, PRIX_SORTIE = 0.10, 0.50  # $ par million de tokens (Haiku 5.5)

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.5",
})


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def telecharger(url):
    time.sleep(0.8)  # on reste poli avec les sites
    r = SESSION.get(url, timeout=25)
    r.raise_for_status()
    return r.text


# ── Texte ───────────────────────────────────────────────────────────────────

def normaliser(texte, garder_casse=False):
    t = (texte or "").replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae")
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    t = re.sub(r"[^A-Za-z0-9]+", " ", t).strip()
    return t if garder_casse else t.lower()


def _variantes(mot):
    formes = {mot}
    if mot.endswith("eur"):
        formes |= {mot[:-3] + "euse", mot[:-3] + "rice"}
    if mot.endswith("if"):
        formes.add(mot[:-2] + "ive")
    if mot.endswith("ien"):
        formes.add(mot + "ne")
    if mot.endswith("el"):
        formes.add(mot + "le")
    if mot.endswith("al"):
        formes.add(mot[:-2] + "aux")
    alt = "|".join(re.escape(f) for f in sorted(formes, key=len, reverse=True))
    return f"(?:{alt})(?:e?s|x)?"


def compiler_terme(terme):
    brut = normaliser(str(terme), garder_casse=True)
    colle = brut.replace(" ", "")
    sigle = len(colle) <= 4 and colle.isupper()
    mots = brut.split() if sigle else brut.lower().split()
    corps = r"\s+".join(re.escape(m) if sigle else _variantes(m) for m in mots)
    return re.compile(rf"\b{corps}\b"), sigle


class Filtre:
    def __init__(self, cfg):
        self.competences = {c: [compiler_terme(t) for t in termes]
                            for c, termes in cfg["competences"].items()}
        self.exclusions = [compiler_terme(t) for t in cfg.get("exclusions") or []]

    @staticmethod
    def _touche(termes, texte):
        bas, casse = normaliser(texte), normaliser(texte, garder_casse=True)
        return any(rx.search(casse if sigle else bas) for rx, sigle in termes)

    def competences_de(self, texte):
        return [c for c, termes in self.competences.items() if self._touche(termes, texte)]

    def exclue(self, titre):
        return self._touche(self.exclusions, titre)


def date_relative(texte):
    t = normaliser(texte)
    if not t:
        return None
    if "aujourd" in t or "instant" in t or "maintenant" in t:
        return MAINTENANT
    if t.startswith("hier"):
        return MAINTENANT - dt.timedelta(days=1)
    m = re.search(r"(\d+)\s*(minute|min|heure|h|jour|j|semaine|mois)", t)
    if not m:
        return None
    n, unite = int(m.group(1)), m.group(2)
    jours = {"jour": n, "j": n, "semaine": 7 * n, "mois": 30 * n}.get(unite)
    if jours is not None:
        return MAINTENANT - dt.timedelta(days=jours)
    if unite in ("heure", "h"):
        return MAINTENANT - dt.timedelta(hours=n)
    return MAINTENANT - dt.timedelta(minutes=n)


def au_jour(texte):
    """True si la date n'est connue qu'au jour près ("Aujourd'hui", "il y a 3 jours")."""
    return not re.search(r"\d+\s*(minute|min|heure|h)s?\b", normaliser(texte))


def date_iso(texte):
    try:
        d = dt.datetime.fromisoformat(texte.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)
    except (ValueError, AttributeError):
        return None


def nettoyer(t, n=600):
    return re.sub(r"\s+", " ", t or "").strip()[:n]


# ── Sources ─────────────────────────────────────────────────────────────────
# Chaque source renvoie une liste de dicts :
# url, titre, entreprise, lieu, contrat, budget, extrait, contexte, publiee,
# tout_garder (True = on ne filtre pas par mots-clés, la catégorie suffit)

def source_mission_freelances():
    annonces = []
    for categorie, tout in (("graphisme-design", True), ("photo-video-son", True),
                            ("marketing-communication", False)):
        page = BeautifulSoup(telecharger(f"https://www.mission-freelances.fr/missions/{categorie}/"), "lxml")
        for a in page.find_all("a", href=re.compile(r"^/missions/[a-z0-9-]+-[0-9a-f]{8}/?$")):
            morceaux = [x.strip() for x in a.get_text("\n").split("\n") if x.strip()]
            if len(morceaux) < 2:
                continue
            via = next((m[4:] for m in morceaux if m.lower().startswith("via ")), "")
            lieu = morceaux[2] if len(morceaux) > 2 and not morceaux[2].lower().startswith("via ") else ""
            annonces.append(dict(
                url="https://www.mission-freelances.fr" + a["href"], titre=morceaux[1], lieu=lieu,
                contrat="Freelance", via=via, publiee=date_relative(morceaux[-1]), au_jour=au_jour(morceaux[-1]),
                tout_garder=tout))
    return annonces


def source_codeur():
    annonces, limite = [], MAINTENANT - dt.timedelta(hours=30)
    for numero in range(1, 11):
        page = BeautifulSoup(telecharger(f"https://www.codeur.com/projects?page={numero}"), "lxml")
        cartes = [a for a in page.select('a[href^="/projects/"]')
                  if re.match(r"^/projects/\d+", a["href"]) and a.find("h3")]
        if not cartes:
            break
        plus_ancienne = MAINTENANT
        for a in cartes:
            h3 = a.find("h3")
            quand = h3.find_next_sibling("span")
            quand = quand.get_text(" ", strip=True) if quand else ""
            publiee = date_relative(quand)
            plus_ancienne = min(plus_ancienne, publiee or MAINTENANT)
            if "Ouvert" not in a.get_text(" ", strip=True):
                continue
            budget = a.find("span", title="Budget")
            desc = a.find("div", class_=lambda c: c and "line-clamp-3" in c)
            tags = [s.get_text(strip=True) for s in a.find_all("span", class_=lambda c: c and "text-xs" in c)]
            annonces.append(dict(
                url="https://www.codeur.com" + a["href"].split("?")[0], titre=nettoyer(h3.get_text(), 200),
                contrat="Mission", budget=nettoyer(budget.get_text() if budget else "", 60),
                extrait=nettoyer(desc.get_text() if desc else ""), contexte="Tags : " + ", ".join(tags[:12]),
                publiee=publiee, au_jour=au_jour(quand)))
        if plus_ancienne < limite:
            break
    return annonces


CATEGORIES_GRAPHISTE = [
    None, "direction-artistique", "logo", "charte-graphique", "webdesign", "interface-utilisateur",
    "ux-design", "motion-design", "montage-video", "photographie", "retouche-d-images",
    "brochures-et-flyers", "affiche", "infographie", "bannieres",
]


def source_graphiste():
    annonces, deja = [], set()
    for cat in CATEGORIES_GRAPHISTE:
        url = "https://graphiste.com/projects" if cat is None else f"https://graphiste.com/categories/{cat}/projects"
        page = BeautifulSoup(telecharger(url), "lxml")
        for item in page.select("div.list-item"):
            lien = item.select_one('h3 a[href^="/projects/"]')
            if not lien or lien["href"] in deja:
                continue
            deja.add(lien["href"])
            meta = item.select_one(".list-item-meta")
            if "Ouvert" not in (meta.get_text(" ", strip=True) if meta else ""):
                continue
            quand = item.select_one("[data-timeago-date-value]")
            budget = item.select_one('[title^="Budget"]')
            corps = item.select_one(".list-item-body")
            annonces.append(dict(
                url="https://graphiste.com" + lien["href"], titre=nettoyer(lien.get_text(), 200),
                contrat="Mission", budget=nettoyer(budget.get_text() if budget else "", 60),
                extrait=nettoyer(corps.get_text() if corps else ""),
                publiee=date_iso(quand["data-timeago-date-value"]) if quand else None, tout_garder=True))
    return annonces


CONTRATS_WTTJ = {"full_time": "CDI", "freelance": "Freelance", "temporary": "CDD", "part_time": "Temps partiel",
                 "internship": "Stage", "apprenticeship": "Alternance", "vie": "VIE"}


def source_wttj():
    annonces, deja = [], set()
    for slug in CONFIG.get("wttj") or []:
        for numero in (1, 2):
            url = f"https://www.welcometothejungle.com/fr/pages/emploi-{slug}" + (f"?page={numero}" if numero > 1 else "")
            html = telecharger(url)
            m = re.search(r'window.__INITIAL_DATA__\s*=\s*(".*?");?\s*\n', html, re.S)
            if not m:
                raise ValueError(f"données introuvables sur {url}")
            donnees = json.loads(json.loads(m.group(1)))
            for job in _parcourir(donnees):
                org = job.get("organization") or {}
                lien = f"https://www.welcometothejungle.com/fr/companies/{org.get('slug')}/jobs/{job.get('slug')}"
                contrat = job.get("contract_type") or ""
                if lien in deja or contrat in ("internship", "apprenticeship"):
                    continue
                deja.add(lien)
                villes = sorted({o.get("city") or "" for o in job.get("offices") or []} - {""})
                secteurs = ", ".join(s.get("name", "") for s in org.get("sectors") or [] if isinstance(s, dict))
                annonces.append(dict(
                    url=lien, titre=job.get("name") or "", entreprise=org.get("name") or "",
                    lieu=", ".join(villes) + (" · télétravail" if job.get("remote") in ("fulltime", "full") else ""),
                    contrat=CONTRATS_WTTJ.get(contrat, contrat), extrait=nettoyer(job.get("summary")),
                    contexte=nettoyer(f"Entreprise : {org.get('summary') or ''} Secteurs : {secteurs}", 300),
                    publiee=date_iso(job.get("published_at"))))
    return annonces


def _parcourir(o):
    if isinstance(o, dict):
        if "published_at" in o and "name" in o and "organization" in o:
            yield o
        for v in o.values():
            yield from _parcourir(v)
    elif isinstance(o, list):
        for v in o:
            yield from _parcourir(v)


def source_hellowork():
    annonces, deja = [], set()
    for recherche in CONFIG.get("recherches") or []:
        url = f"https://www.hellowork.com/fr-fr/emploi/recherche.html?k={quote_plus(recherche)}&st=date"
        page = BeautifulSoup(telecharger(url), "lxml")
        for form in page.select('form[action*="hideoffermodalframeview"]'):
            champ = lambda nom: (form.find("input", {"name": nom}) or {}).get("value", "")
            ident = champ("offerId")
            if not ident or ident in deja:
                continue
            deja.add(ident)
            carte = form
            for _ in range(3):
                carte = carte.parent
            lignes = [l.strip() for l in carte.get_text("\n").split("\n") if l.strip()]
            quand = next((l for l in lignes if l.lower().startswith("il y a") or "hier" in l.lower()
                          or "aujourd" in l.lower()), "")
            contrat = next((l for l in lignes if l in ("CDI", "CDD", "Freelance", "Indépendant", "Intérim",
                                                       "Stage", "Alternance")), "")
            if contrat in ("Stage", "Alternance"):
                continue
            lieu = next((l for l in lignes if re.search(r" - \d{2,3}$", l) or l == "Télétravail"), "")
            annonces.append(dict(
                url=f"https://www.hellowork.com/fr-fr/emplois/{ident}.html", titre=champ("title"),
                entreprise=champ("company") or "(confidentiel)", lieu=lieu, contrat=contrat,
                publiee=date_relative(quand), au_jour=au_jour(quand)))
    return annonces


def _source_suisse(hote):
    base = ("https://www.jobup.ch/fr/emplois/", "https://www.jobup.ch/fr/emplois/detail/") if hote == "jobup" else \
           ("https://www.jobs.ch/fr/offres-emplois/", "https://www.jobs.ch/fr/offres-emplois/detail/")
    annonces, deja = [], set()
    for recherche in CONFIG.get("recherches") or []:
        html = telecharger(f"{base[0]}?term={quote(recherche)}&sort-by=date")
        i = html.find("__INIT__")
        if i < 0:
            raise ValueError("données introuvables")
        donnees, _ = json.JSONDecoder().raw_decode(html[html.find("{", i):])
        resultats = donnees.get("vacancy", {}).get("results", {}).get("main", {}).get("results", [])
        for r in resultats:
            if r["id"] in deja:
                continue
            deja.add(r["id"])
            taux = r.get("employmentGrades") or []
            annonces.append(dict(
                url=f"{base[1]}{r['id']}/", titre=r.get("title") or "",
                entreprise=(r.get("company") or {}).get("name") or "", lieu=r.get("place") or "",
                contrat=("Taux " + "-".join(str(t) for t in taux) + " %") if taux else "",
                publiee=date_iso(r.get("initialPublicationDate") or r.get("publicationDate"))))
    return annonces


SOURCES = [
    ("Mission-freelances", source_mission_freelances),
    ("Codeur", source_codeur),
    ("Graphiste.com", source_graphiste),
    ("Welcome to the Jungle", source_wttj),
    ("HelloWork", source_hellowork),
    ("jobup.ch", lambda: _source_suisse("jobup")),
    ("jobs.ch", lambda: _source_suisse("jobs")),
]
SOURCES_FREELANCE = {"Mission-freelances", "Codeur", "Graphiste.com"}


# ── Tri par Claude Haiku ────────────────────────────────────────────────────

CONSIGNE = """Tu tries des annonces pour Hugo, directeur artistique freelance basé à Toulouse. Il travaille à distance pour toute la France et la Suisse romande, et sur place en Occitanie.
Ses compétences :
- Branding : direction artistique, identité visuelle, logo, charte graphique, print, campagnes, social ads (créas publicitaires Meta, TikTok, LinkedIn).
- UI/UX : webdesign, landing pages, UI d'application, maquettes Figma, animation d'interface.
- Photo/Vidéo : shooting photo, tournage, montage vidéo, motion design.

Pour chaque annonce, renvoie :
- garder : true si quelqu'un (agence, marque, startup, particulier, intermédiaire) cherche une personne pour un travail créatif qui entre dans ces compétences. false si le travail est hors créa (développement pur, commercial, rédaction seule, SEO, community management sans création), si c'est un freelance qui propose ses propres services, ou si c'est un stage ou une alternance.
- besoin : "freelance" pour une mission, une prestation, un devis, un renfort, un contrat freelance, indépendant, portage ou mandat ; "cdi_agence" pour un poste salarié (CDI, CDD) dans une agence, un studio créatif ou une boîte de production ; "autre" pour un poste salarié chez un annonceur qui n'est pas une agence.
- competence : la compétence principale demandée : "Branding", "UI/UX", "Photo/Vidéo", ou "Autre créa".
- feu : true seulement pour les meilleures : besoin freelance clairement au cœur de ses compétences (DA, identité, social ads, webdesign/UI, vidéo/motion), annonceur crédible (agence, marque, entreprise), et pas un micro-budget (moins de 300 €) ni un concours. Une mission longue ou récurrente est un plus.
- annonceur : "agence" (agence, studio, boîte de prod), "entreprise" (marque, startup, PME, association, institution), "intermediaire" (ESN, cabinet de recrutement, plateforme qui relaie pour un client), "particulier", ou "inconnu".
- resume : une phrase en français de 120 caractères maximum : ce qui est demandé, puis le budget, la durée ou le lieu s'ils sont indiqués. Pas de formule d'introduction.
Réponds pour chaque annonce reçue, avec son id exact."""

SCHEMA = {
    "type": "object",
    "properties": {"annonces": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "garder": {"type": "boolean"},
            "besoin": {"type": "string", "enum": ["freelance", "cdi_agence", "autre"]},
            "competence": {"type": "string", "enum": ["Branding", "UI/UX", "Photo/Vidéo", "Autre créa"]},
            "feu": {"type": "boolean"},
            "annonceur": {"type": "string", "enum": ["agence", "entreprise", "intermediaire", "particulier", "inconnu"]},
            "resume": {"type": "string"},
        },
        "required": ["id", "garder", "besoin", "competence", "feu", "annonceur", "resume"],
        "additionalProperties": False,
    }}},
    "required": ["annonces"],
    "additionalProperties": False,
}

SIGNAL_FREELANCE = re.compile(r"\b(freelance|free lance|independant|mission|prestataire|prestation|mandat|portage|devis)\b")


def tri_de_secours(a):
    """Sans Haiku : on garde ce qui ressemble à du freelance, catégorie = 1er mot-clé trouvé."""
    texte = normaliser(" ".join([a["titre"], a.get("contrat", ""), a.get("extrait", "")]))
    freelance = a["source"] in SOURCES_FREELANCE or bool(SIGNAL_FREELANCE.search(texte))
    a.update(garder=freelance, besoin="freelance" if freelance else "autre",
             competence=(a.get("mots") or ["Autre créa"])[0], feu=False, annonceur="inconnu",
             resume=nettoyer(a.get("extrait"), 140), trie=False)


def trier(annonces, conso):
    cle = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not cle:
        log("Pas de clé ANTHROPIC_API_KEY : tri par mots-clés seulement.")
        for a in annonces:
            tri_de_secours(a)
        return False
    import anthropic
    client = anthropic.Anthropic(api_key=cle)
    actif = True
    for i in range(0, len(annonces), 20):
        lot = annonces[i:i + 20]
        envoi = [dict(id=a["id"], source=a["source"] + (f" (via {a['via']})" if a.get("via") else ""),
                      titre=a["titre"], annonceur=a.get("entreprise", ""), lieu=a.get("lieu", ""),
                      contrat=a.get("contrat", ""), budget=a.get("budget", ""),
                      texte=nettoyer(a.get("extrait", ""), 500), contexte=nettoyer(a.get("contexte", ""), 300))
                 for a in lot]
        try:
            rep = client.messages.create(
                model=MODELE, max_tokens=8000, system=CONSIGNE,
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                messages=[{"role": "user", "content": json.dumps(envoi, ensure_ascii=False)}],
            )
            conso["entree"] += rep.usage.input_tokens
            conso["sortie"] += rep.usage.output_tokens
            if rep.stop_reason != "end_turn":
                raise ValueError(f"réponse incomplète ({rep.stop_reason})")
            texte = next(b.text for b in rep.content if b.type == "text")
            verdicts = {v["id"]: v for v in json.loads(texte)["annonces"]}
        except anthropic.AuthenticationError:
            log("Clé API refusée : tri par mots-clés seulement.")
            verdicts, actif = {}, False
        except (anthropic.APIError, ValueError, KeyError, StopIteration, json.JSONDecodeError) as e:
            log(f"Tri Haiku en échec sur un lot ({type(e).__name__}: {e}) : tri de secours pour ce lot.")
            verdicts = {}
        for a in lot:
            v = verdicts.get(a["id"])
            if v:
                a.update({k: v[k] for k in ("garder", "besoin", "competence", "feu", "annonceur", "resume")}, trie=True)
            else:
                tri_de_secours(a)
        if not actif:
            for a in annonces[i + 20:]:
                tri_de_secours(a)
            break
    return actif


# ── Notifications ───────────────────────────────────────────────────────────

def notifier(titre, message, urgent=False):
    sujet = os.environ.get("NTFY_TOPIC", "").strip()
    if not sujet:
        log(f"(pas de NTFY_TOPIC) notif non envoyée : {titre}")
        return
    try:
        requests.post("https://ntfy.sh/", timeout=20, json=dict(
            topic=sujet, title=titre, message=message, click=PAGE_URL or None,
            tags=["briefcase"], priority=4 if urgent else 3))
    except requests.RequestException as e:
        log(f"Notif en échec : {e}")


def notifier_nouveautes(nouvelles, premier_passage):
    reglages = CONFIG.get("notifications") or {}
    muettes = set(reglages.get("sans_notif") or [])
    liste = [a for a in nouvelles if a["besoin"] == "freelance" and a["competence"] not in muettes]
    feux = [a for a in liste if a["feu"]]
    if premier_passage:
        notifier("Robot de veille en place ✓", f"{len(liste)} annonces freelance trouvées pour démarrer. "
                 "Les prochaines notifs ne montreront que les nouveautés.")
        return
    mode = reglages.get("mode", "recap")
    if mode == "aucune" or len(liste) < int(reglages.get("minimum", 1)) or (mode == "feu" and not feux):
        return
    titre = f"{len(liste)} nouvelle{'s' if len(liste) > 1 else ''} annonce{'s' if len(liste) > 1 else ''}"
    if feux:
        titre += f" · {len(feux)} 🔥"
    ordre = feux + [a for a in liste if not a["feu"]]
    lignes = [("🔥 " if a["feu"] else "• ") + a["titre"][:70] for a in ordre[:4]]
    if len(ordre) > 4:
        lignes.append(f"… et {len(ordre) - 4} autre{'s' if len(ordre) > 5 else ''}")
    notifier(titre, "\n".join(lignes), urgent=bool(feux))


# ── Page ────────────────────────────────────────────────────────────────────

def liens_linkedin():
    base = "https://www.linkedin.com/search/results/content/?keywords={}&datePosted=%22past-24h%22&sortBy=%22date_posted%22"
    return [dict(nom=nom, url=base.format(quote(requete))) for nom, requete in (CONFIG.get("linkedin") or {}).items()]


def ecrire_page(annonces, sources, conso_mois, tri_actif):
    donnees = dict(
        maj=MAINTENANT.isoformat(), annonces=annonces, sources=sources, linkedin=liens_linkedin(),
        tri_actif=tri_actif, cout_mois=round(conso_mois.get("dollars", 0), 3),
        signaux_indirects=bool((CONFIG.get("page") or {}).get("signaux_indirects")),
        competences=list(CONFIG["competences"].keys()),
        jours=int((CONFIG.get("page") or {}).get("jours_affiches", 14)),
    )
    gabarit = (RACINE / "page.html").read_text(encoding="utf-8")
    json_page = json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")
    (DOCS / "index.html").write_text(gabarit.replace("/*DONNEES*/null", json_page), encoding="utf-8")


# ── Passage complet ─────────────────────────────────────────────────────────

def lire_json(chemin, defaut):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return defaut


def ecrire_json(chemin, valeur):
    chemin.write_text(json.dumps(valeur, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    DATA.mkdir(exist_ok=True)
    DOCS.mkdir(exist_ok=True)
    filtre = Filtre(CONFIG)
    jours = int((CONFIG.get("page") or {}).get("jours_affiches", 14))
    limite = MAINTENANT - dt.timedelta(days=jours)

    vues = lire_json(DATA / "vues.json", {})          # id -> date de 1re vue
    affichees = lire_json(DATA / "annonces.json", [])  # annonces retenues
    etat = lire_json(DATA / "etat.json", {"pannes": {}, "conso": {}})
    premier_passage = not vues

    sources, candidates = [], []
    for nom, fonction in SOURCES:
        try:
            lot = fonction()
            log(f"{nom} : {len(lot)} annonces lues")
            sources.append(dict(nom=nom, ok=True, lues=len(lot), nouvelles=0))
            etat["pannes"][nom] = 0
        except Exception as e:  # une source en panne ne bloque pas les autres
            log(f"{nom} : ÉCHEC {type(e).__name__}: {e}")
            sources.append(dict(nom=nom, ok=False, lues=0, nouvelles=0, erreur=f"{type(e).__name__}"))
            etat["pannes"][nom] = etat["pannes"].get(nom, 0) + 1
            if etat["pannes"][nom] == 3:
                notifier(f"⚠️ Source en panne : {nom}", "Elle échoue depuis 3 passages. "
                         "Ouvre une session Claude pour la réparer.")
            continue
        for a in lot:
            a["source"] = nom
            candidates.append(a)

    nouvelles, ce_passage = [], set()
    for a in candidates:
        a["id"] = hashlib.sha1(a["url"].encode()).hexdigest()[:12]
        if a["id"] in ce_passage or a["id"] in vues:
            continue
        ce_passage.add(a["id"])
        vues[a["id"]] = MAINTENANT.isoformat()
        if a.get("publiee") and a["publiee"] < limite:
            continue
        if filtre.exclue(a["titre"]):
            continue
        a["mots"] = filtre.competences_de(" ".join([a["titre"], a.get("extrait", ""), a.get("contexte", "")]))
        if not a["mots"] and not a.get("tout_garder"):
            continue
        nouvelles.append(a)
    log(f"{len(nouvelles)} nouvelles annonces à trier")

    conso = {"entree": 0, "sortie": 0}
    tri_actif = trier(nouvelles, conso) if nouvelles else bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())
    mois = MAINTENANT.strftime("%Y-%m")
    conso_mois = etat["conso"].setdefault(mois, {"entree": 0, "sortie": 0, "dollars": 0.0})
    conso_mois["entree"] += conso["entree"]
    conso_mois["sortie"] += conso["sortie"]
    conso_mois["dollars"] = (conso_mois["entree"] * PRIX_ENTREE + conso_mois["sortie"] * PRIX_SORTIE) / 1e6
    log(f"Haiku : {conso['entree']} tokens lus, {conso['sortie']} écrits")

    retenues = []
    for a in nouvelles:
        if not a["garder"] or a["besoin"] == "autre":
            continue
        retenues.append(dict(
            id=a["id"], url=a["url"], titre=a["titre"], entreprise=a.get("entreprise", ""),
            lieu=a.get("lieu", ""), contrat=a.get("contrat", ""), budget=a.get("budget", ""),
            source=a["source"], via=a.get("via", ""), competence=a["competence"], besoin=a["besoin"],
            feu=a["feu"], annonceur=a["annonceur"], resume=a["resume"], trie=a["trie"],
            date=(a.get("publiee") or MAINTENANT).isoformat(), date_connue=bool(a.get("publiee")),
            au_jour=bool(a.get("publiee")) and bool(a.get("au_jour")),
            vue_le=MAINTENANT.isoformat()))
        for s in sources:
            if s["nom"] == a["source"]:
                s["nouvelles"] += 1

    affichees = [a for a in retenues + affichees if date_iso(a["date"]) >= limite]
    affichees.sort(key=lambda a: a["date"], reverse=True)
    oubli = (MAINTENANT - dt.timedelta(days=120)).isoformat()
    vues = {k: v for k, v in vues.items() if v >= oubli}

    ecrire_json(DATA / "vues.json", vues)
    ecrire_json(DATA / "annonces.json", affichees)
    ecrire_json(DATA / "etat.json", etat)
    ecrire_page(affichees, sources, conso_mois, tri_actif)
    notifier_nouveautes(retenues, premier_passage)
    log(f"Terminé : {len(retenues)} retenues ce passage, {len(affichees)} affichées.")


if __name__ == "__main__":
    main()
