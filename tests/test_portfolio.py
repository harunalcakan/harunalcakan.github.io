import json,re,sys,tempfile,unittest,xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from build import build,read_data,render,validate
class Scan(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.ids=[];self.headings=[];self.lang=None;self.bad_img=[];self.title=0
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="html":self.lang=d.get("lang")
        if tag=="title":self.title+=1
        if tag=="h1":self.headings.append(tag)
        if "id" in d:self.ids.append(d["id"])
        if tag in ("a","link") and d.get("href"):self.links.append(d["href"])
        if tag in ("script","img") and d.get("src"):self.links.append(d["src"])
        if tag=="img" and "alt" not in d:self.bad_img.append(d["src"])
class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.output=Path(cls.tmp.name)/"public";build(output=cls.output);cls.data=read_data()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_bilingual_and_status(self):
        for lang in ["en","tr"]:
            p=self.output/("tr" if lang=="tr" else "")/"software.html";text=p.read_text()
            from build import LABEL, esc
            for sw in self.data["software"]:
                self.assertIn(esc(sw["name"]),text)
                label=LABEL[lang][{"development":"dev","released":"released","draft":"draft"}[sw["status"]]]
                self.assertIn(label,text)
    def test_uniform_software_and_research(self):
        from build import esc
        import copy
        d=copy.deepcopy(self.data)
        for status in ("development","released","draft"):
            d["software"].append({"name":"Layout Test "+status,"status":status,"acronym":"","link":"",
                                  "en":{"description":"","features":[]},"tr":{"description":"","features":[]}})
        for lang in ("en","tr"):
            d["locales"][lang]["researchInterests"]=[]
            software=render(d,lang,"software",ROOT/"media")
            research=render(d,lang,"research",ROOT/"media")
            self.assertEqual(software.count('class="software-card"'),len(d["software"]))
            self.assertNotIn('class="software-mark"',software)
            self.assertNotIn('class="idea-grid"',software)
            self.assertNotIn('class="idea-grid"',research)
            self.assertNotIn(
                "<h2>Research interests</h2>" if lang=="en"
                else "<h2>Araştırma ilgileri</h2>",
                research
            )
            for item in d["software"]:
                self.assertIn("<h2>"+esc(item["name"])+"</h2>",software)
                self.assertIn('class="status '+item["status"]+'"',software)
            self.assertIn('class="timeline"',render(d,lang,"about",ROOT/"media"))
    def test_independent_about_biographies(self):
        import copy
        d=copy.deepcopy(self.data)
        for lang in ("en","tr"):
            l=d["locales"][lang]
            l["bio"]="HOME BIO ONLY "+lang
            l.pop("aboutBio",None)
            validate(d)
            self.assertEqual(l["aboutBio"],"")
            self.assertNotIn('class="lead about-bio"',render(d,lang,"about",ROOT/"media"))
            self.assertIn(l["bio"],render(d,lang,"index",ROOT/"media"))
            l["aboutBio"]="ABOUT BIO ONLY "+lang
            self.assertIn(l["aboutBio"],render(d,lang,"about",ROOT/"media"))
            self.assertNotIn(l["bio"],render(d,lang,"about",ROOT/"media"))
            self.assertNotIn(l["aboutBio"],render(d,lang,"index",ROOT/"media"))
            l["aboutBio"]="   "
            self.assertNotIn('class="lead about-bio"',render(d,lang,"about",ROOT/"media"))
    def test_visual_sections_preserve_source_and_stay_local(self):
        import copy
        d=copy.deepcopy(self.data)
        for lang in ("en","tr"):
            d["locales"][lang]["hiddenSections"]=[]
            page=render(d,lang,"index",ROOT/"media")
            self.assertIn('data-visual-section="index:research_focus"',page)
            self.assertNotIn('visual-editor.js',page)
            d["locales"][lang]["hiddenSections"]=["index:research_focus"]
            self.assertNotIn('data-visual-section="index:research_focus"',render(d,lang,"index",ROOT/"media"))
            self.assertIn(__import__("html").escape(d["locales"][lang]["focus"],quote=True),render(d,lang,"research",ROOT/"media"))
            d["locales"][lang]["hiddenSections"]=[]
            self.assertIn('data-visual-section="index:research_focus"',render(d,lang,"index",ROOT/"media"))
    def test_contact_text_independence(self):
        import copy
        d=copy.deepcopy(self.data)
        for lang in ("en","tr"):
            loc=d["locales"][lang]
            loc["hiddenSections"]=[]
            loc.pop("homeContactIntro",None);loc.pop("contactIntro",None)
            validate(d)
            self.assertEqual(loc["homeContactIntro"],loc["contactIntro"])
            loc["homeContactIntro"]="HOME CONTACT "+lang
            loc["contactIntro"]="CONTACT PAGE "+lang
            self.assertIn(loc["homeContactIntro"],render(d,lang,"index",ROOT/"media"))
            self.assertNotIn(loc["contactIntro"],render(d,lang,"index",ROOT/"media"))
            self.assertIn(loc["contactIntro"],render(d,lang,"contact",ROOT/"media"))
            self.assertNotIn(loc["homeContactIntro"],render(d,lang,"contact",ROOT/"media"))
            loc["homeContactIntro"]=""
            self.assertIn('class="contact-banner" id="contact"><a ',render(d,lang,"index",ROOT/"media"))
            self.assertIn(loc["contactIntro"],render(d,lang,"contact",ROOT/"media"))
    def test_visual_buttons_are_independent(self):
        import copy
        d=copy.deepcopy(self.data)
        for lang in ("en","tr"):
            d["locales"][lang]["buttonOverrides"]={}
        d["locales"]["en"]["buttonOverrides"]={"about:download":{"hidden":True},"about:cv":{"label":"My academic CV","url":"https://example.com/cv"}}
        validate(d)
        out=render(d,"en","about",ROOT/"media")
        self.assertNotIn('data-visual-button="about:download"',out)
        self.assertIn('data-visual-button="about:cv" href="https://example.com/cv"',out)
        self.assertIn("My academic CV",out)
        self.assertIn('data-visual-button="index:download"',render(d,"en","index",ROOT/"media"))
        self.assertIn('data-visual-button="about:download"',render(d,"tr","about",ROOT/"media"))
        d["locales"]["en"]["buttonOverrides"]["about:download"]["hidden"]=False
        self.assertIn('data-visual-button="about:download"',render(d,"en","about",ROOT/"media"))
        self.assertIn('id="print-cv"',render(d,"en","cv",ROOT/"media"))
        d["locales"]["en"]["buttonOverrides"]["about:cv"]["url"]="javascript:alert(1)"
        with self.assertRaises(ValueError):validate(d)
    def test_all_internal_links(self):
        for path in self.output.rglob("*.html"):
            scanner=Scan();scanner.feed(path.read_text());self.assertEqual(len(scanner.ids),len(set(scanner.ids)),str(path))
            self.assertFalse(scanner.bad_img);self.assertEqual(scanner.title,1)
            for href in scanner.links:
                parsed=urlsplit(href)
                if parsed.scheme or parsed.netloc:continue
                target=path if not parsed.path else (self.output/parsed.path.lstrip("/") if parsed.path.startswith("/") else path.parent/unquote(parsed.path))
                if target.is_dir():target=target/"index.html"
                self.assertTrue(target.exists(),f"{path.name}: {href}")
                if parsed.fragment and target.suffix==".html":
                    dest=Scan();dest.feed(target.read_text());self.assertIn(parsed.fragment,dest.ids,f"{path.name}: {href}")
    def test_accessibility_and_static_content(self):
        for lang in ["en","tr"]:
            for page in ["index","about","research","publications","software","contact","cv","notes"]:
                path=self.output/("tr" if lang=="tr" else "")/(page+".html");html=path.read_text()
                sc=Scan();sc.feed(html);self.assertEqual(sc.lang,lang);self.assertEqual(len(sc.headings),1);self.assertIn('id="main"',html)
                self.assertIn('hreflang="en"',html);self.assertIn('hreflang="tr"',html)
                self.assertNotRegex(html,r'<script[^>]+src="https?://')
                payload=re.search(r'<script type="application/ld\+json">(.*?)</script>',html).group(1);json.loads(payload)
    def test_publication_preservation(self):
        for lang in ["en","tr"]:
            html=(self.output/("tr" if lang=="tr" else "")/"publications.html").read_text()
            import html as ht
            for item in self.data["publications"]["articles"]+self.data["publications"]["conferences"]:
                self.assertIn(ht.escape(item["title"],quote=True),html)
    def test_pdf_and_private_files(self):
        for lang in ["en","tr"]:
            p=self.output/"assets/cv"/f"harun-nalcakan-cv-{lang}.pdf"
            self.assertTrue(p.read_bytes().startswith(b"%PDF"));self.assertGreater(p.stat().st_size,1000)
        for p in ["tools","content","media",".github","editor.html","site.json",".local-backups"]:
            self.assertFalse((self.output/p).exists())
    def test_sitemap_no_empty_notes(self):
        tree=ET.parse(self.output/"sitemap.xml");urls=[x.text for x in tree.iter() if x.tag.endswith("}loc")]
        self.assertIn(self.data["site"]["baseUrl"]+"/",urls)
        for lang in ["en","tr"]:
            if not self.data["locales"][lang]["literatureNotes"]:self.assertNotIn(self.data["site"]["baseUrl"]+("/tr/" if lang=="tr" else "/")+"notes.html",urls)
    def test_escape_and_invalid_url(self):
        import copy
        s=copy.deepcopy(self.data);s["locales"]["en"]["bio"]='<img src=x onerror=alert(1)>'
        html=render(s,"en","index",ROOT/"media");self.assertNotIn('<img src=x onerror',html);self.assertIn('&lt;img',html)
        s["site"]["baseUrl"]="javascript:alert(1)"
        with self.assertRaises(ValueError):validate(s)
if __name__=="__main__":unittest.main()
