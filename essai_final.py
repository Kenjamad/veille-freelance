"""Essai séparé : comparer les annonces qui se ressemblent, deux fois de suite, sans rien publier."""
import base64, copy, gzip, json, shutil, subprocess, sys, time
for f in ("robot.py", "config.yml"): shutil.copy("nouveau/" + f, "robot/" + f)
sys.path.insert(0, "robot")
import robot
from concurrent.futures import ThreadPoolExecutor
A = robot.lire_json(robot.DATA / "annonces.json", []); conso = {"entree": 0, "sortie": 0}
for a in A: a["cout"] = robot.cout_reponse(a["source"], a.get("via", ""))
P = robot.ressemblances(A); t = time.time(); print(len(A), "annonces,", len(P), "paires à comparer")
sorties = list(ThreadPoolExecutor(2).map(lambda _: robot.lire_doublons(P, conso), range(2)))
print("durée", round(time.time() - t), "s,", [sum(v.values()) for v in sorties], "paires réunies")
print("jetons des deux tours", conso, "soit", round(conso["entree"] * .1e-6 + conso["sortie"] * .5e-6, 4), "$")
clair = gzip.compress(json.dumps({"tours": sorties}, ensure_ascii=False).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
