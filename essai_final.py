"""Essai du robot modifié : 1) nouveau tri sur les posts déjà reçus (relus gratuitement chez Apify), 2) un passage réel sur 24 h.
Rien n'est publié. Le journal n'affiche que des compteurs ; le détail sort chiffré."""
import base64, concurrent.futures as cf, datetime as dt, gzip, json, shutil, subprocess, sys, time
shutil.copy("nouveau/robot.py", "robot/robot.py"); shutil.copy("nouveau/config.yml", "robot/config.yml")
sys.path.insert(0, "robot")
import robot
F, IGNORER = robot.Filtre(robot.CONFIG), robot.CONFIG["linkedin_auto"]["ignorer"]

def trier(annonces):
    uniques = {}
    for a in annonces:
        a["id"], a["source"] = robot.identifiant(a["url"]), "LinkedIn"
        a["mots"] = F.competences_de(" ".join([a["titre"], a["extrait"], a["contexte"]]))
        if a["mots"] and not F.exclue(a["titre"]): uniques.setdefault(a["id"], a)
    L = list(uniques.values()); lots = [L[i:i + 15] for i in range(0, len(L), 15)]; conso = [{"entree": 0, "sortie": 0} for _ in lots]
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda k: robot.trier(lots[k], conso[k], robot.CONSIGNE_LINKEDIN), range(len(lots))))
    return L, sum(c["entree"] for c in conso) * .1e-6 + sum(c["sortie"] for c in conso) * .5e-6

def resume(nom, L, haiku, **plus):
    g = [a for a in L if a["garder"] and a["trie"]]
    print(nom, json.dumps(dict(tries=len(L), gardes=len(g), freelance=sum(a["besoin"] == "freelance" for a in g), pepites=sum(a["pepite"] for a in g),
                               non_tries=sum(not a["trie"] for a in L), haiku_dollars=round(haiku, 4), **plus)))

def relire():
    runs = robot.appel_apify("GET", f"/acts/{robot.ACTEUR_LINKEDIN}/runs", limit=100, desc=1)["data"]["items"]
    runs = [r for r in runs if r["status"] == "SUCCEEDED" and r["startedAt"] < DEBUT]
    with cf.ThreadPoolExecutor(8) as ex:
        bruts = [p for lot in ex.map(lambda r: robot.appel_apify("GET", f"/datasets/{r['defaultDatasetId']}/items", clean="true", format="json"), runs) for p in lot]
    L, h = trier([a for a in (robot.annonce_linkedin(p, IGNORER) for p in bruts) if a]); return L, h, len(bruts)

def passage():
    t = time.time(); lot = robot.source_linkedin(); s = round(time.time() - t); L, h = trier(lot); return L, h, len(lot), s

DEBUT = dt.datetime.now(dt.timezone.utc).isoformat()
with cf.ThreadPoolExecutor(2) as ex: r, p = ex.submit(relire), ex.submit(passage); (R, hr, nr), (P, hp, np_, s) = r.result(), p.result()
resume("posts déjà reçus :", R, hr, bruts=nr); resume("passage réel 24 h :", P, hp, francais=np_, secondes=s)
print("crédit Apify utilisé ce mois-ci :", round(robot.appel_apify("GET", "/users/me/limits")["data"]["current"]["monthlyUsageUsd"], 4), "$ sur 5")
clair = gzip.compress(json.dumps({"relu": R, "passage": P}, ensure_ascii=False, default=str).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
