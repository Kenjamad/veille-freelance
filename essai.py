"""Essai séparé : recherche web Anthropic limitée aux posts publics LinkedIn.
Ne contacte que l'API Anthropic. Le journal n'affiche que des compteurs ; le détail sort chiffré."""
import base64, concurrent.futures as cf, datetime as dt, gzip, http.client, json, os, re, subprocess, sys, time
import veille_linkedin as proto

CLE, MODELE, PLAFOND = os.environ["ANTHROPIC_API_KEY"].strip(), "claude-haiku-5-5", 30
PLAN = json.load(open("plan.json", encoding="utf-8"))
JOUR = dt.datetime.now(proto.PARIS).date()

def capacites():
    c = http.client.HTTPSConnection("api.anthropic.com", timeout=30)
    c.request("GET", f"/v1/models/{MODELE}", headers={"x-api-key": CLE, "anthropic-version": "2023-06-01"})
    r = c.getresponse(); d = json.loads(r.read())
    return r.status, ((d.get("capabilities") or {}).get("server_tools") or {})

def corps(t):
    q = t["q"] + (f" after:{JOUR - dt.timedelta(days=7)}" if t.get("after") else "")
    b = proto.request_body(MODELE, q, JOUR, t.get("pays", "FR"))
    if t.get("domaines"): b["tools"][0]["allowed_domains"] = t["domaines"]
    if t.get("libre"): del b["tools"][0]["allowed_domains"]
    if t.get("recent"): b["tools"][0].update(type="web_search_20260318", allowed_callers=["direct"])
    if t.get("consigne"): b["system"] = PLAN["consignes"][t["consigne"]]
    if t.get("reglage"): b["max_tokens"] = 6000; b["output_config"] = {"effort": "low"}
    return b

def appel(t):
    debut, conn = time.time(), http.client.HTTPSConnection("api.anthropic.com", timeout=120)
    try:
        conn.request("POST", "/v1/messages", json.dumps(corps(t)).encode(),
                     {"x-api-key": CLE, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        r = conn.getresponse(); d = json.loads(r.read())
    except Exception as e:
        return {"t": t, "statut": type(e).__name__}
    finally:
        conn.close()
    def net(o):
        if isinstance(o, dict): return {k: net(v) for k, v in o.items() if k not in ("encrypted_content", "encrypted_index", "signature")}
        return [net(x) for x in o] if isinstance(o, list) else o
    return {"t": t, "statut": r.status, "s": round(time.time() - debut, 1), "le": dt.datetime.now(dt.timezone.utc).isoformat(), "rep": net(d)}

taches = PLAN["taches"]
assert len(taches) <= PLAFOND, "trop de recherches"
statut, outils = capacites()
print("modèle", statut, json.dumps(outils)[:300])
with cf.ThreadPoolExecutor(3) as ex: res = list(ex.map(appel, taches))
tot = {"recherches": 0, "entree": 0, "sortie": 0}
for r in res:
    u = (r.get("rep") or {}).get("usage") or {}
    n = (u.get("server_tool_use") or {}).get("web_search_requests") or 0
    tot["recherches"] += n; tot["entree"] += u.get("input_tokens") or 0; tot["sortie"] += u.get("output_tokens") or 0
    blocs = [b for b in (r.get("rep") or {}).get("content", []) if b.get("type") == "web_search_tool_result"]
    nb = sum(len(b["content"]) if isinstance(b.get("content"), list) else 0 for b in blocs)
    print(r["t"]["nom"], r["statut"], (r.get("rep") or {}).get("stop_reason"), "recherches", n, "résultats", nb)
tot["dollars"] = round(tot["recherches"] * .01 + tot["entree"] * .1e-6 + tot["sortie"] * .5e-6, 4)
print("total", json.dumps(tot))
clair = gzip.compress(json.dumps({"total": tot, "res": res}, ensure_ascii=False).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
