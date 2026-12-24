"""Essai des notes et du journal des rejets, sur une copie jetable. Rien n'est publié, aucune notif, aucun message.
Le journal n'affiche que des compteurs ; le détail sort chiffré."""
import base64, concurrent.futures as cf, gzip, json, os, shutil, subprocess, sys, time
shutil.copy("nouveau/robot.py", "robot/robot.py"); shutil.copy("nouveau/config.yml", "robot/config.yml")
sys.path.insert(0, "robot"); os.environ["EVENEMENT"] = "workflow_dispatch"
import robot
A = robot.lire_json(robot.DATA / "annonces.json", [])
robot.ecrire_json(robot.DATA / "vues.json", {a["id"]: a["vue_le"] for a in A})  # tout ce qui n'est pas affiché est relu
robot.SOURCES = [(n, f) for n, f in robot.SOURCES if n != "LinkedIn"]
robot.notifier = lambda *a, **k: None
robot.preparer_messages = lambda *a, **k: None
robot.lu_aujourdhui = lambda nom: False
un_lot = robot.trier
def trier(annonces, conso, en_plus=""):
    lots = [annonces[i:i + 15] for i in range(0, len(annonces), 15)]; c = [{"entree": 0, "sortie": 0} for _ in lots]
    with cf.ThreadPoolExecutor(6) as ex: ok = list(ex.map(lambda k: un_lot(lots[k], c[k], en_plus), range(len(lots))))
    for x in c: conso["entree"] += x["entree"]; conso["sortie"] += x["sortie"]
    print("tri :", len(annonces), "annonces,", sum(a["trie"] for a in annonces), "triées,", c); return all(ok)
robot.trier = trier
t = time.time(); robot.main(); print("durée", round(time.time() - t), "s")
D = {k: robot.lire_json(p, None) for k, p in dict(annonces=robot.DATA / "annonces.json", rejets=robot.DOCS / "rejets.json", controle=robot.DATA / "controle.json", etat=robot.DATA / "etat.json").items()}
print({k: len(v) for k, v in D.items()})
clair = gzip.compress(json.dumps(D, ensure_ascii=False).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
