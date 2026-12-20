import copy, html, json, shutil, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from build import render, read_data
from restore_legacy import restore, migrate, MARKER

class LegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=json.loads((ROOT/"content/legacy_snapshot.json").read_text())
        # Reconstruct original records from the exact snapshot, with v2-only fields
        # seeded from the maintained schema; later edits cannot invalidate archival tests.
        cls.base=read_data()
        cls.base.pop("migrations",None)
        cls.base["software"]=[]
        for kind in ("articles","conferences"):
            cls.base["publications"][kind]=copy.deepcopy(cls.old["en"]["publications"][kind])
        for p in cls.base["publications"]["articles"]:p.pop("citations",None)
        for lang,l in cls.base["locales"].items():
            for k in ("projects","researchAreas","thesis","literatureNotes"):
                l[k]=copy.deepcopy(cls.old[lang][k])
            l["projects"][1]["status"]=""
            l.pop("notesIntro",None);l.pop("notesEmpty",None)
            l["methods"].pop("hardware",None)
        cls.base["scholar"]={"updatedAt":"2026-08-31T12:18:40Z","citations":14,"hIndex":2,"i10Index":1}
        cls.data=restore(cls.base,cls.old)
    def test_exact_original_publications(self):
        for lang in ("en","tr"):
            for kind in ("articles","conferences"):
                original=self.old[lang]["publications"][kind]
                actual=self.data["publications"][kind]
                for p in original:
                    saved=next(x for x in actual if x["title"]==p["title"])
                    for k in p:
                        if k not in ("citations",): self.assertEqual(p[k],saved[k])
                    if "citations" in p:self.assertEqual(p["citations"],saved["citations"])
    def test_preserved_and_restored_sections(self):
        for lang in ("en","tr"):
            old=self.old[lang];l=self.data["locales"][lang]
            site={p:render(self.data,lang,p,ROOT/"media") for p in ("index","about","research","publications","software","notes")}
            for h in site.values():self.assertIn('href="notes.html"',h)
            self.assertIn("h-index",site["index"])
            self.assertIn("Google Scholar",site["index"])
            self.assertIn("2026-08-31",site["index"])
            self.assertIn(html.escape(old["literatureNotesIntro"]),site["notes"])
            for oldidea in old["tools"]["developed"]:
                self.assertNotIn("<h3>"+html.escape(oldidea["name"])+"</h3>",site["research"])
                self.assertNotIn('class="idea-grid"',site["research"])
                self.assertIn(oldidea["name"],site["software"])
            for key in ("language","subject","type"):
                self.assertIn(html.escape(l["thesis"][key]),site["about"])
            for item in old["tools"]["hardwareItems"]:self.assertIn(html.escape(item),site["research"])
            self.assertIn("Recorded citations: 0" if lang=="en" else "Kayıtlı atıf: 0",site["publications"])
    def test_one_time_and_local_edits(self):
        base=copy.deepcopy(self.base)
        base["locales"]["en"]["bio"]="My new locally approved bio"
        base["publications"]["articles"][0]["citations"]=99
        base["locales"]["en"]["projects"][1]["status"]="Completed"
        d=restore(base,self.old)
        self.assertEqual(d["locales"]["en"]["bio"],"My new locally approved bio")
        self.assertEqual(d["publications"]["articles"][0]["citations"],99)
        self.assertEqual(d["locales"]["en"]["projects"][1]["status"],"Completed")
        self.assertIn(MARKER,d["migrations"])
        self.assertEqual(d,restore(d,self.old))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);c=root/"site.json";c.write_text(json.dumps(base))
            photo=root/"profile.jpg";photo.write_bytes(b"local original photo")
            before=c.read_bytes()
            backup=migrate(c,backup_dir=root/"backups")
            self.assertEqual((backup/"site.json").read_bytes(),before)
            self.assertEqual(photo.read_bytes(),b"local original photo")
            self.assertIsNone(migrate(c,backup_dir=root/"backups"))
