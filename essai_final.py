"""Essai des appels d'offres, sur une copie jetable. Rien n'est publié, aucune notif. Les avis sont publics ; le détail sort chiffré."""
import base64, concurrent.futures as cf, gzip, json, shutil, subprocess, sys, time
shutil.copy("nouveau/robot.py", "robot/robot.py"); shutil.copy("nouveau/config.yml", "robot/config.yml")
sys.path.insert(0, "robot")
import robot
robot.notifier = lambda *a, **k: None
robot.DOCS.mkdir(exist_ok=True)
un = robot.trier_appels
def trier(avis, conso):
    lots = [avis[i:i + 12] for i in range(0, len(avis), 12)]; c = [{"entree": 0, "sortie": 0} for _ in lots]
    with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(lambda k: un(lots[k], c[k]), range(len(lots))))
    for x in c: conso["entree"] += x["entree"]; conso["sortie"] += x["sortie"]
    print(c); return [a for r in R for a in r]
robot.trier_appels = trier
t = time.time(); conso = {"entree": 0, "sortie": 0}; etat = {"pannes": {}}; S = []
A, neufs = robot.passage_appels(S, {}, etat, conso)
print("durée", round(time.time() - t), "s", conso, S, len(A), len(neufs), robot.LUS)
clair = gzip.compress(json.dumps(dict(appels=A, conso=conso, sources=S, controle=robot.CONTROLE), ensure_ascii=False).encode())
der = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", "public.pem"], input=clair, capture_output=True, check=True).stdout
b = base64.b64encode(der).decode()
for i in range(0, len(b), 4000): print("CHIFFRE:" + b[i:i + 4000])
