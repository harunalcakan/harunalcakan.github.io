import base64,copy,json,shutil,sys,tempfile,threading,unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"tools"))
import editor
class EditorTests(unittest.TestCase):
    def test_real_local_api_save_and_preview(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"content").mkdir();shutil.copy2(ROOT/"content/site.json",root/"content/site.json");shutil.copytree(ROOT/"media",root/"media")
            original={k:getattr(editor,k) for k in ["ROOT","CONTENT","MEDIA","PUBLIC","BACKUPS","PORT"]}
            editor.ROOT=root;editor.CONTENT=root/"content/site.json";editor.MEDIA=root/"media";editor.PUBLIC=root/"public";editor.BACKUPS=root/".local-backups"
            try:
                editor.build(source=editor.CONTENT,media=editor.MEDIA,output=editor.PUBLIC)
                srv=ThreadingHTTPServer(("127.0.0.1",0),editor.Handler);editor.PORT=srv.server_address[1];t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
                url=f"http://127.0.0.1:{editor.PORT}"
                def get(path):
                    with urlopen(url+path,timeout=10) as r:return r.read()
                state=json.loads(get("/api/state"));data=state["data"];original_bytes=editor.CONTENT.read_bytes()
                def post(data,token,uploads=None):
                    req=Request(url+"/api/save",data=json.dumps({"data":data,"uploads":uploads or {}}).encode(),headers={"Content-Type":"application/json","X-Editor-Token":token},method="POST")
                    try:
                        with urlopen(req,timeout=20) as r:return r.status,json.loads(r.read())
                    except HTTPError as e:return e.code,json.loads(e.read())
                try:
                    self.assertEqual(post(data,"wrong")[0],403)
                    self.assertEqual(editor.CONTENT.read_bytes(),original_bytes)
                    invalid=copy.deepcopy(data);invalid["site"]["email"]="invalid"
                    self.assertEqual(post(invalid,state["token"])[0],400)
                    self.assertEqual(editor.CONTENT.read_bytes(),original_bytes)
                    data["locales"]["en"]["bio"]="Local save integration test."
                    data["software"]=[{"name":"Editable Test Software","status":"development","acronym":"","link":"",
                        "en":{"description":"English description only","features":[]},
                        "tr":{"description":"","features":[]}}]
                    data["locales"]["en"]["news"]=[{"title":"News save integration test","date":"","summary":"","link":""}]
                    png="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aZV0AAAAASUVORK5CYII="
                    status,receipt=post(data,state["token"],{"profile":{"data":png}})
                    self.assertEqual(status,200,receipt);self.assertTrue(receipt["ok"])
                    self.assertIn(b"Local save integration test.",get("/preview/index.html"))
                    self.assertIn(b'<script src="/visual-editor.js" defer>',get("/preview/index.html"))
                    self.assertNotIn(b'visual-editor.js',(editor.PUBLIC/"index.html").read_bytes())
                    for lang in ("en", "tr"):
                        data["locales"][lang]["hiddenSections"]=[]
                    data["locales"]["en"]["hiddenSections"]=["index:research_focus"]
                    self.assertEqual(post(data,state["token"])[0],200)
                    self.assertNotIn(b'data-visual-section="index:research_focus"',get("/preview/index.html"))
                    self.assertIn(b'data-visual-section="index:research_focus"',get("/preview/tr/index.html"))
                    data["locales"]["en"]["hiddenSections"]=[]
                    self.assertEqual(post(data,state["token"])[0],200)
                    self.assertIn(b'data-visual-section="index:research_focus"',get("/preview/index.html"))
                    self.assertIn("aboutBio",json.loads(get("/api/state"))["data"]["locales"]["en"])
                    self.assertNotIn(b'Local save integration test.',get("/preview/about.html"))
                    data["locales"]["en"]["aboutBio"]="Independent About editor test."
                    self.assertEqual(post(data,state["token"])[0],200)
                    self.assertIn(b"Independent About editor test.",get("/preview/about.html"))
                    self.assertNotIn(b"Independent About editor test.",get("/preview/index.html"))
                    data["locales"]["en"]["aboutBio"]=""
                    self.assertEqual(post(data,state["token"])[0],200)
                    self.assertNotIn(b'class="lead about-bio"',get("/preview/about.html"))
                    self.assertIn(b"News save integration test",get("/preview/index.html"))
                    self.assertIn(b"Editable Test Software",get("/preview/software.html"))
                    self.assertTrue((editor.PUBLIC/"assets/images/profile.png").is_file())
                    self.assertTrue((root/receipt["backup"]/"site.json").is_file())
                    self.assertEqual(post(data,state["token"],{"profile":None})[0],200)
                    self.assertFalse((editor.PUBLIC/"assets/images/profile.png").exists())
                    self.assertIn(b'monogram',get("/preview/index.html"))
                finally:srv.shutdown();srv.server_close();t.join()
            finally:
                for k,v in original.items():setattr(editor,k,v)
if __name__=="__main__":unittest.main()
