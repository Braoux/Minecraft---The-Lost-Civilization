// Prototype de campagne hors Minecraft. Exécuter : node campaign/pionniers.mjs
const indice = "Sous le seuil du refuge, une plaque porte le dessin d’une roue. Quelqu’un a vécu ici avant nous.";
const valide = nom => typeof nom === "string" && /^[a-z0-9_]{1,16}$/i.test(nom);
function charger(data) {
  const {version, refuge, voix} = JSON.parse(data);
  if (version !== 1 || typeof refuge !== "boolean" || !Array.isArray(voix) ||
      !voix.every(valide) || voix.length > 2 || (!refuge && voix.length)) throw Error("État invalide");
  const noms = voix.map(v => v.toLowerCase());
  if (new Set(noms).size !== noms.length) throw Error("Doublon");
  return {version, refuge, voix: noms};
}
function action(s, choix, acteur) {
  if (!valide(acteur)) throw Error("Acteur invalide");
  const nom = acteur.toLowerCase();
  if (choix === "inscrire_refuge") return {...s, refuge: true};
  if (choix === "choisir_fouille") {
    if (!s.refuge || s.voix.length === 2 || s.voix.includes(nom)) return s;
    return {...s, voix: [...s.voix, nom]};
  }
  if (choix === "retirer_accord") return s.voix.length === 2 ? s : {...s, voix: s.voix.filter(v => v !== nom)};
  throw Error("Événement inconnu");
}
function journal(s) {
  return ["Les pionniers : le carnet du refuge",
    s.refuge ? "Le refuge est inscrit au carnet." : "Quand vous aurez un foyer, vous pourrez l’inscrire au carnet.",
    s.voix.length === 2 ? indice : "Fouille du seuil facultative : deux volontaires peuvent l’ouvrir."];
}
let n = 0;
const egal = (a,b) => { if (JSON.stringify(a) !== JSON.stringify(b)) throw Error(JSON.stringify({a,b})); n++; };
const refuse = f => { try { f(); } catch { n++; return; } throw Error("Action acceptée par erreur"); };
const neuf = {version: 1, refuge: false, voix: []};
egal(action(neuf, "choisir_fouille", "Alice"), neuf);
const foyer = action(neuf, "inscrire_refuge", "Bob");
egal(action(foyer, "inscrire_refuge", "Alice"), foyer);
const attente = action(foyer, "choisir_fouille", "Alice");
egal(action(attente, "choisir_fouille", "ALICE"), attente);
egal(action(attente, "retirer_accord", "Alice"), foyer);
const decouverte = action(attente, "choisir_fouille", "Bob");
egal(action(decouverte, "retirer_accord", "Alice"), decouverte);
egal(action(decouverte, "choisir_fouille", "Claire"), decouverte);
const reprise = charger(JSON.stringify(decouverte));
egal(journal(decouverte), journal(reprise));
egal(journal(reprise)[2], indice);
egal(journal(neuf)[2].includes(indice), false);
refuse(() => action(foyer, "modifier_recettes", "Alice"));
refuse(() => charger('{"version":1,"refuge":true,"voix":["Alice","ALICE"]}'));
console.log(n + " assertions Pionniers : OK");
