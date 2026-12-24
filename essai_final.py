"""Essai séparé, tour 2 : posts LinkedIn publics des dernières 24 h via Apify, puis tri Haiku du robot.
Aucun compte LinkedIn, aucune annonce publiée. Le journal n'affiche que des compteurs ; le détail sort chiffré."""
import base64, concurrent.futures as cf, datetime as dt, gzip, json, os, re, statistics, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
sys.path.insert(0, "robot")

API, ACTEUR = "https://api.apify.com/v2", "cornersight~linkedin-post-search"
JETON = os.environ.get("APIFY_TOKEN", "").strip()
PLAN = json.load(open("plan_apify.json", encoding="utf-8"))
UTC = dt.timezone.utc
FINI = {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}

def appel(methode, chemin, corps=None, **params):
    url = f"{API}{chemin}" + ("?" + urllib.parse.urlencode(params) if params else "")
    r = urllib.request.Request(url, method=methode, data=json.dumps(corps).encode() if corps is not None else None,
                               headers={"Authorization": f"Bearer {JETON}", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=90) as rep: return json.loads(rep.read())

def date_post(ident):
    return dt.datetime.fromtimestamp((int(ident) >> 22) / 1000, UTC)   # la date est dans le numéro du post

def chercher(t):
    debut, res = time.time(), {"t": t, "posts": [], "statut": "?", "le": dt.datetime.now(UTC).isoformat()}
    try:
        run = appel("POST", f"/acts/{ACTEUR}/runs", {"keywords": [t["q"]], "datePosted": t.get("quand", "PAST_24_HOURS"),
                    "sort": t.get("tri", "DATE_POSTED"), "maxPosts": t.get("max", 40)},
                    waitForFinish=60, timeout=150, maxTotalChargeUsd=0.05)["data"]
        while run["status"] not in FINI and time.time() - debut < 200:
            run = appel("GET", f"/actor-runs/{run['id']}", waitForFinish=30)["data"]
        res.update(statut=run["status"], message=run.get("statusMessage"), dollars=run.get("usageTotalUsd"), evenements=run.get("chargedEventCounts"))
        res["posts"] = appel("GET", f"/datasets/{run['defaultDatasetId']}/items", clean="true", format="json")
    except urllib.error.HTTPError as e: res.update(statut=f"HTTP {e.code}", message=e.read().decode(errors="replace")[:400])
    except Exception as e: res.update(statut=type(e).__name__, message=str(e)[:300])
    res["s"] = round(time.time() - debut, 1)
    return res

def main():
    if not JETON: print("APIFY_TOKEN absent des secrets GitHub : rien n'a été lancé."); return
    moi = appel("GET", "/users/me")["data"]; formule = (moi.get("plan") or {}).get("id", "?")
    print("formule Apify :", formule)
    if formule != "FREE" and not PLAN.get("payant_ok"): print("Ce n'est pas la formule gratuite : j'arrête."); return
    import yaml, robot
    taches = [{"nom": f"actuel · {n}", "q": q, **PLAN.get("options_actuels", {})} for n, q in yaml.safe_load(open("robot/config.yml", encoding="utf-8"))["linkedin"].items()] if PLAN.get("actuels") else []
    taches += PLAN["taches"]
    assert sum(t.get("max", 40) for t in taches) <= 630, "trop de posts demandés"
    with cf.ThreadPoolExecutor(5) as ex: res = list(ex.map(chercher, taches))
    filtre, uniques = robot.Filtre(robot.CONFIG), {}
    for r in res:
        for x in r["posts"]:
            m = re.search(r"(\d{19})", (x.get("postUrn") or "") + " " + (x.get("postUrl") or ""))
            if not m: continue
            x["ident"], x["date_id"] = m[1], date_post(m[1]).isoformat()
            a = robot.annonce_linkedin(x)  # None si le post n'est pas en français : on le garde ici pour mesurer l'anglais
            if a is None:
                mots, robot.MOTS_FRANCAIS = robot.MOTS_FRANCAIS, set(robot.normaliser(x.get("text") or "").split())
                a = robot.annonce_linkedin(x); robot.MOTS_FRANCAIS = mots
                if a is None: continue
                a["autre_langue"] = True
            a.update(id=m[1], source="LinkedIn", date=x["date_id"], recherches=[]); a.pop("publiee", None)
            a = uniques.setdefault(m[1], a)
            a["recherches"].append(r["t"]["nom"])
    posts = list(uniques.values())
    for a in posts:
        a["exclue"] = bool(filtre.exclue(a["titre"])); a["mots"] = filtre.competences_de(a["titre"] + " " + a["texte"])
    conso = [{"entree": 0, "sortie": 0} for _ in range(0, len(posts), 15)]
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda k: robot.trier(posts[k * 15:k * 15 + 15], conso[k], robot.CONSIGNE_LINKEDIN), range(len(conso))))
    haiku = sum(c["entree"] for c in conso) * .1e-6 + sum(c["sortie"] for c in conso) * .5e-6
    now, garde = dt.datetime.now(UTC), lambda a: a.get("garder") and a.get("besoin") == "freelance"
    for r in res:
        ages = sorted((now - dt.datetime.fromisoformat(x["date_id"])).total_seconds() / 3600 for x in r["posts"] if "date_id" in x)
        ids = {x["ident"] for x in r["posts"] if x.get("ident") in uniques}
        print(f"{r['t']['nom']:<34} {r['statut']:<10} posts {len(r['posts']):>3} | " + (f"âge min {ages[0]:.1f} h, médian {statistics.median(ages):.1f} h, max {ages[-1]:.1f} h" if ages else "aucun") +
              f" | freelance gardés {sum(garde(uniques[i]) for i in ids)} | {r['s']} s")
    tot = {"recherches": len(res), "posts": sum(len(r["posts"]) for r in res), "uniques": len(posts), "moins_24h": sum((now - date_post(a["id"])).total_seconds() < 90000 for a in posts),
           "gardes_freelance": sum(map(garde, posts)), "pepites": sum(bool(garde(a) and a.get("pepite")) for a in posts), "non_tries_haiku": sum(not a.get("trie") for a in posts),
           "apify_dollars": round(.0007 * sum(len(r["posts"]) for r in res), 4), "haiku_dollars": round(haiku, 4)}
    print("total", json.dumps(tot))
    try: print("crédit Apify utilisé ce mois-ci :", round(appel("GET", "/users/me/limits")["data"]["current"]["monthlyUsageUsd"], 4), "$ sur 5")
    except Exception as e: print("crédit utilisé : illisible", type(e).__name__)
    clair = gzip.compress(json.dumps({"total": tot, "res": res, "posts": posts}, ensure_ascii=False, default=str).encode())
    der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
    b = base64.b64encode(der).decode()
    for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])

if __name__ == "__main__": main()
