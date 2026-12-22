"""Heures de passage du robot (ligne « passages » de config.yml, heure de Paris).

GitHub lance les tâches programmées quand il peut : souvent des heures en retard, parfois jamais.
Lancé seul (python creneaux.py), ce fichier décide si le robot doit passer :
- un passage est dû et pas encore fait : tout de suite ;
- le prochain est dans moins de 3 h : on attend l'heure, puis le robot passe ;
- sinon : rien à faire.
Il n'utilise que la bibliothèque standard, pour répondre en une seconde."""
import datetime as dt
import json
import os
import re
import time
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent
PARIS = ZoneInfo("Europe/Paris")
AVANCE = 0.25     # le passage de 9 h peut commencer à 8 h 45
ATTENTE_MAX = 3   # heures
PASSAGES = [9, 11, 14, 17]


def creneau_du(local, heures, faits):
    """Identifiant du passage à faire maintenant, ou None. Un passage raté se rattrape jusqu'au
    suivant ; celui du soir, jusqu'à minuit."""
    dus = [h for h in sorted(heures) if local.hour + local.minute / 60 >= h - AVANCE]
    if not dus:
        return None
    ident = f"{local:%Y-%m-%d}-{dus[-1]}"
    return None if ident in faits else ident


def secondes_avant(local, heures):
    """Secondes avant le prochain passage d'aujourd'hui, ou None s'il est dans plus de ATTENTE_MAX heures."""
    ecoulees = local.hour * 3600 + local.minute * 60 + local.second
    restes = [(h - AVANCE) * 3600 - ecoulees for h in heures]
    restes = [r for r in restes if 0 < r <= ATTENTE_MAX * 3600]
    return min(restes) if restes else None


def main():
    passer = True
    if os.environ.get("EVENEMENT") != "workflow_dispatch":
        config = (RACINE / "config.yml").read_text(encoding="utf-8")
        m = re.search(r"^passages:\s*\[([^\]]*)\]", config, re.M)
        heures = [int(h) for h in re.findall(r"\d+", m.group(1))] if m else PASSAGES
        try:
            faits = json.loads((RACINE / "data/etat.json").read_text(encoding="utf-8")).get("creneaux", [])
        except (FileNotFoundError, json.JSONDecodeError):
            faits = []
        local = dt.datetime.now(PARIS)
        if not creneau_du(local, heures, faits):
            reste = secondes_avant(local, heures)
            passer = reste is not None
            if passer:
                print(f"Il est {local:%H:%M} à Paris : j'attends {reste / 60:.0f} min.", flush=True)
                time.sleep(reste + 5)
    print("Le robot passe." if passer else "Rien à faire maintenant.")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"passer={'oui' if passer else 'non'}\n")


if __name__ == "__main__":
    main()
