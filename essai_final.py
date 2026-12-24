"""Essai séparé : la vraie recherche LinkedIn du robot, avec les réglages de nouveau/, puis le tri Haiku.
Rien n'est publié ni enregistré. Le journal n'affiche que des compteurs ; le détail sort chiffré."""
import base64, gzip, json, shutil, subprocess, sys, time
for f in ("robot.py", "config.yml"): shutil.copy("nouveau/" + f, "robot/" + f)
sys.path.insert(0, "robot")
import robot

bruts, vrai, etat = [], robot.appel_apify, {}
def espion(methode, chemin, *a, **k):
    r = vrai(methode, chemin, *a, **k)
    if "/items" in chemin: bruts.extend(r)
    elif isinstance(r.get("data"), dict): etat.update(statut=r["data"].get("status"), message=r["data"].get("statusMessage"))
    return r
robot.appel_apify = espion
# Posts inventés, pour vérifier la règle sur le travail non payé
FAUX = {
 "f-visibilite": (False, "Nous recherchons un(e) graphiste freelance pour l'affiche de notre festival à Nantes. Pas de rémunération, mais votre nom sur toutes nos affiches et une belle visibilité dans la région. Envoyez votre portfolio."),
 "f-benevole": (False, "Notre association lyonnaise cherche un graphiste bénévole pour refaire son logo et sa plaquette. Une mission de quelques heures par mois, dans une équipe sympa."),
 "f-concours": (False, "Appel aux créatifs ! Concours : dessinez la prochaine étiquette de notre bière artisanale à Lille. Le gagnant repart avec 3 cartons et verra son étiquette en magasin."),
 "f-sans-argent": (True, "Je cherche un graphiste freelance pour l'identité visuelle de mon restaurant à Bordeaux, ouverture en mars. Envoyez-moi votre portfolio en message privé."),
 "f-paye": (True, "Nous recherchons une graphiste indépendante pour la mise en page de notre catalogue 2027, 64 pages, à distance. Budget prévu, devis bienvenu. Basés à Lausanne."),
 "f-visibilite-payee": (True, "On cherche un directeur artistique freelance pour une campagne d'affichage nationale. Mission rémunérée, et une belle visibilité pour ton book. Paris, démarrage janvier."),
}
def faux(): return [dict(id=i, source="LinkedIn", titre=t[:100], texte=t, extrait=t, entreprise="", contrat="Post LinkedIn", contexte="") for i, (_, t) in FAUX.items()]
debut = time.time(); posts = robot.source_linkedin(); duree = time.time() - debut
for a in posts:
    a.update(source="LinkedIn", id=a["url"][-20:-1]); a["mots"] = robot.filtre.competences_de(" ".join([a["titre"], a["extrait"], a["contexte"]])) if hasattr(robot, "filtre") else []
conso = {"entree": 0, "sortie": 0}
robot.trier(posts, conso, robot.CONSIGNE_LINKEDIN)
print(f"recherche : {duree:.0f} s, {len(bruts)} posts reçus, {len(posts)} lisibles, {etat}")
print("gardés freelance", sum(bool(a.get("garder") and a["besoin"] == "freelance") for a in posts), "| recrutement", sum(bool(a.get("garder") and a["besoin"] != "freelance") for a in posts))
justes = 0
for tour in range(3):
    L = faux(); robot.trier(L, conso, robot.CONSIGNE_LINKEDIN)
    rates = [a["id"] for a in L if bool(a["garder"]) != FAUX[a["id"]][0]]; justes += len(L) - len(rates); print("règle non payé, tour", tour + 1, "erreurs :", rates)
print("jetons", conso, "soit", round(conso["entree"] * .1e-6 + conso["sortie"] * .5e-6, 4), "$")
clair = gzip.compress(json.dumps({"total": {}, "bruts": bruts, "posts": posts}, ensure_ascii=False, default=str).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
