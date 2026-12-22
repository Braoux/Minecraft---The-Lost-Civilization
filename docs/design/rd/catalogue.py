"""Catalogue R&D synthétique, sans dépendance."""
import argparse,json,re,pathlib,unittest,copy
P=pathlib.Path(__file__).parent
KEYS=set("id version title family tags ticket status author date problem intention context loop risk variants tech effort fallback hypothesis test failure source transfer evidence related decision estimate".split())
STATUS={"idée","documentée","évaluée","sélectionnée","prototype-vérifié","playtestée","adoptable","écartée","à-retravailler"}
def validate(d):
 def need(ok,msg):
  if not ok: raise ValueError(msg)
 need(set(d)=={"schema","cards"} and d["schema"]==1 and isinstance(d["cards"],list),"enveloppe")
 manifest=json.loads((P/"PROOFS.json").read_text());need(set(manifest)=={"schema","proofs"} and manifest["schema"]==1,"manifest preuves")
 proofs=manifest["proofs"]
 for fname,proof in proofs.items():
  path=pathlib.PurePosixPath(fname);need(not path.is_absolute() and ".." not in path.parts and (P/path).is_file(),"preuve absente")
  need(set(proof)=={"level","subjects","result","limits"} and proof["level"] in {"synthetic","actual-server","actual-client","human-playtest"} and proof["result"] in {"pass","fail","inconclusive"} and isinstance(proof["subjects"],list) and proof["subjects"] and bool(proof["limits"]),"métadonnées preuve")
 ids=set()
 for c in d["cards"]:
  need(set(c)==KEYS,"champs")
  need(bool(re.fullmatch(r"[a-z]+(?:-[a-z]+)*",c["id"])) and c["id"] not in ids,"identifiant")
  ids.add(c["id"])
  need(type(c["version"]) is int and c["version"]>=1 and type(c["ticket"]) is int,"version/ticket")
  need(c["status"] in STATUS,"état")
  for key in KEYS-{"version","ticket","tags","source","evidence","related"}:
   need(isinstance(c[key],str) and bool(c[key].strip()),"texte:"+key)
  need(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}",c["date"])),"date")
  for k in ("tags","related","evidence"):
   need(isinstance(c[k],list) and all(isinstance(s,str) and s.strip() for s in c[k]),k)
   need(len(set(c[k]))==len(c[k]),"doublons "+k)
  need(bool(c["tags"]),"tags")
  s=c["source"];need(set(s)=={"name","url","observation","date"} and s["url"].startswith("https://") and all(s.values()),"source")
  for f in c["evidence"]:
   path=pathlib.PurePosixPath(f)
   need(not path.is_absolute() and ".." not in path.parts and (P/path).is_file() and f in proofs and c["id"] in proofs[f]["subjects"],"preuve absente ou hors sujet")
  if c["status"] in {"prototype-vérifié","playtestée","adoptable","écartée","à-retravailler"}:need(bool(c["evidence"]),"état sans preuve")
  if c["status"] in {"playtestée","adoptable"}:need(any(proofs[f]["level"]=="human-playtest" for f in c["evidence"]),"preuve humaine requise")
  if c["status"]=="adoptable":need(any(proofs[f]["level"]=="human-playtest" and proofs[f]["result"]=="pass" for f in c["evidence"]),"preuve humaine positive requise")
  need(c["decision"]=="non-adoptée","décision hors format MVP")
 for c in d["cards"]:need(set(c["related"])<=ids-{c["id"]},"lien rompu")
 for proof in proofs.values():need(set(proof["subjects"])<=ids,"sujet preuve inconnu")
 return d
def selected(d,tag=None,status=None,query=None,ticket=None):
 return sorted((c for c in d["cards"] if (not tag or tag in c["tags"]) and (not status or status==c["status"]) and (not ticket or ticket==c["ticket"]) and (not query or query.casefold() in " ".join(c[k] for k in ("id","title","problem","loop")).casefold())),key=lambda c:c["id"])
def index(cards):
 rows=["# Catalogue synthétique R&D","", "| ID | Concept | Famille | État | Ticket | Tags |","|---|---|---|---|---|---|"]
 rows.extend("| {id} | {title} | {family} | {status} | #{ticket} | {tags} |".format(**(c|{"tags":", ".join(c["tags"])})) for c in cards)
 return "\n".join(rows)+"\n"
def rebuild(stock,occupied,receipts,token,cost=3,span=("a","b","c")):
 """Pure synthetic model; no terrain, inventory, I/O or runtime."""
 if token in receipts: return stock,occupied,receipts,"déjà-appliqué"
 if stock<cost or occupied.intersection(span): return stock,occupied,receipts,"refus"
 return stock-cost,occupied.union(span),receipts|{token},"appliqué"
class Test(unittest.TestCase):
 def setUp(self):self.d=json.loads((P/"cards.json").read_text())
 def test_full(self):
  cards=selected(validate(self.d))
  self.assertGreaterEqual(len(cards),12)
  self.assertEqual({c["id"] for c in cards},{c["id"] for c in self.d["cards"]})
 def test_extensible(self):
  sample=copy.deepcopy(self.d["cards"][0])
  sample.update(id="fixture-extension",status="documentée",evidence=[],related=[self.d["cards"][0]["id"]])
  self.d["cards"].append(sample)
  self.assertIn("fixture-extension",{c["id"] for c in selected(validate(self.d))})
 def test_duplicated(self):
  self.d["cards"].append(copy.deepcopy(self.d["cards"][0]))
  with self.assertRaisesRegex(ValueError,"identifiant"):validate(self.d)
 def test_broken_link(self):
  self.d["cards"][0]["related"]=["absent"]
  with self.assertRaisesRegex(ValueError,"lien"):validate(self.d)
 def test_false_maturity(self):
  self.d["cards"][0]["status"]="playtestée"
  with self.assertRaisesRegex(ValueError,"preuve"):validate(self.d)
 def test_insecure_source(self):
  self.d["cards"][0]["source"]["url"]="http://example.test/"
  with self.assertRaisesRegex(ValueError,"source"):validate(self.d)
 def test_synthetic_not_playtest(self):
  c=next(x for x in self.d["cards"] if x["id"]=="corridor-inspectable");c["status"]="playtestée"
  with self.assertRaisesRegex(ValueError,"preuve humaine"):validate(self.d)
 def test_wrong_proof_subject(self):
  self.d["cards"][0]["evidence"]=["ESSAI.md"]
  with self.assertRaisesRegex(ValueError,"hors sujet"):validate(self.d)
 def test_untyped_proof(self):
  self.d["cards"][0]["evidence"]=["README.md"]
  with self.assertRaisesRegex(ValueError,"hors sujet"):validate(self.d)
 def test_determinism(self):
  i=index(selected(self.d));self.d["cards"].reverse();self.assertEqual(i,index(selected(self.d)));self.assertEqual(i,(P/"INDEX.md").read_text())
 def test_late_collision(self):
  s=(8,{"c"},set());self.assertEqual(rebuild(*s,"R"),(*s,"refus"))
 def test_insufficient(self):
  s=(2,set(),set());self.assertEqual(rebuild(*s,"R"),(*s,"refus"))
 def test_commit_and_replay(self):
  a=rebuild(8,set(),set(),"R");self.assertEqual(a,(5,{"a","b","c"},{"R"},"appliqué"))
  self.assertEqual(rebuild(*a[:3],"R"),(*a[:3],"déjà-appliqué"))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--tag");p.add_argument("--status");p.add_argument("--query");p.add_argument("--ticket",type=int);p.add_argument("--full",action="store_true");p.add_argument("--test",action="store_true")
 a=p.parse_args()
 if a.test:unittest.main(argv=["catalogue"],verbosity=2)
 else:
  cards=selected(validate(json.loads((P/"cards.json").read_text())),a.tag,a.status,a.query,a.ticket)
  print(json.dumps(cards,ensure_ascii=False,indent=2) if a.full else index(cards),end="")

