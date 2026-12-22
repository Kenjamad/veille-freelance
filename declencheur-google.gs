/**
 * Réveille le robot de veille à l'heure, depuis ton compte Google (gratuit).
 *
 * 1. Sur script.google.com : Nouveau projet, efface tout, colle ce fichier, enregistre.
 * 2. Paramètres du projet (roue dentée), Propriétés du script : ajoute JETON, avec un jeton GitHub
 *    limité à ce dépôt (Contents : Read and write). Ne le mets nulle part ailleurs.
 * 3. Reviens au code, choisis la fonction « installer », clique sur Exécuter et accepte.
 *
 * Si GitHub refuse l'appel (jeton expiré par exemple), Google t'envoie un e-mail.
 */
const DEPOT = "Kenjamad/veille-freelance";

function installer() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  // Passages à 9 h, 11 h, 14 h et 17 h. Google vise l'heure à 15 min près : on part en avance, le robot attend ensuite l'heure juste.
  [8, 10, 13, 16].forEach(h => ScriptApp.newTrigger("reveiller").timeBased()
    .inTimezone("Europe/Paris").atHour(h).nearMinute(25).everyDays(1).create());
  reveiller(); // essai tout de suite : si le passage est déjà fait, le robot s'arrête seul
}

function reveiller() {
  const jeton = PropertiesService.getScriptProperties().getProperty("JETON");
  if (!jeton) throw new Error("Ajoute d'abord la propriété JETON (Paramètres du projet).");
  UrlFetchApp.fetch(`https://api.github.com/repos/${DEPOT}/dispatches`, {
    method: "post",
    contentType: "application/json",
    headers: { Authorization: "Bearer " + jeton.trim(), Accept: "application/vnd.github+json" },
    payload: JSON.stringify({ event_type: "passage" }),
  });
}
