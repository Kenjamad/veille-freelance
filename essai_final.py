"""Essai séparé : relever les agences dans les annonces déjà en ligne, deux fois de suite, sans rien publier."""
import base64, copy, gzip, json, shutil, subprocess, sys, time
for f in ("robot.py", "config.yml"): shutil.copy("nouveau/" + f, "robot/" + f)
sys.path.insert(0, "robot")
import robot
A = robot.lire_json(robot.DATA / "annonces.json", []); sorties, conso = [], {"entree": 0, "sortie": 0}
bruts, vrai = [], robot.lire_agences
def espion(l, c): r = vrai(l, c); bruts.append(r); return r
robot.lire_agences = espion
for tour in range(2):
    L, t = copy.deepcopy(A), time.time(); ag = robot.passage_agences(L, {}, conso); sorties.append(ag)
    print("tour", tour + 1, ":", sum("agence" in a for a in L), "annonces lues,", len(ag), "agences,", round(time.time() - t), "s")
print("jetons des deux tours", conso, "soit", round(conso["entree"] * .1e-6 + conso["sortie"] * .5e-6, 4), "$")
clair = gzip.compress(json.dumps({"agences": sorties, "bruts": bruts}, ensure_ascii=False).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
