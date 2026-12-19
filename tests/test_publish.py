"""Publish against a simulated local GitHub remote, including automatic Scholar sync."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from publish import publish

class PublishTests(unittest.TestCase):
    def test_one_button_initial_patch_content_and_scholar_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);remote=tmp/"remote.git";repo=tmp/"repo";repo.mkdir()
            def run(*args,cwd=repo):
                return subprocess.run(["git",*args],cwd=cwd,check=True,text=True,capture_output=True).stdout.strip()
            run("init","--bare",str(remote),cwd=tmp)
            run("init","-b","main");run("config","user.name","Test");run("config","user.email","test@example.com")
            (repo/"content").mkdir();shutil.copy2(ROOT/"content/site.json",repo/"content/site.json")
            shutil.copytree(ROOT/"media",repo/"media")
            (repo/".gitignore").write_text("public/\n.local-backups/\n")
            run("add",".");run("commit","-m","initial")
            run("remote","add","origin",str(remote));run("push","-u","origin","main")
            content=repo/"content/site.json"
            data=json.loads(content.read_text());data["locales"]["en"]["bio"]="Updated website biography.";content.write_text(json.dumps(data))
            (repo/"unexpected.py").write_text("unrelated file")
            (repo/"tools").mkdir();(repo/"tools/publish.py").write_text("# updated publisher")
            with self.assertRaises(ValueError):publish(repo)
            result=publish(repo,{str(remote)})
            self.assertTrue(result["changed"])
            self.assertEqual(run("--git-dir",str(remote),"rev-parse","main"),run("rev-parse","HEAD"))
            self.assertEqual(json.loads(run("--git-dir",str(remote),"show","main:content/site.json")),data)
            self.assertEqual(run("--git-dir",str(remote),"show","main:tools/publish.py"),"# updated publisher")
            self.assertNotIn("unexpected.py",run("--git-dir",str(remote),"ls-tree","-r","--name-only","main").splitlines())
            self.assertTrue((repo/"unexpected.py").exists())
            self.assertFalse(publish(repo,{str(remote)})["changed"])

            # Simulate the GitHub Actions Scholar refresh during later editing.
            other=tmp/"bot"
            run("clone","-b","main",str(remote),str(other),cwd=tmp)
            run("config","user.name","Scholar Bot",cwd=other)
            run("config","user.email","bot@example.com",cwd=other)
            bot_data=json.loads((other/"content/site.json").read_text())
            bot_data["scholar"]["citations"]=int(bot_data["scholar"]["citations"])+10
            (other/"content/site.json").write_text(json.dumps(bot_data,ensure_ascii=False,indent=2)+"\n")
            run("add","content/site.json",cwd=other);run("commit","-m","Scholar refresh",cwd=other);run("push","origin","main",cwd=other)
            data=json.loads(content.read_text())
            data["locales"]["tr"]["bio"]="Yerel yeni biyografi."
            content.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
            result=publish(repo,{str(remote)})
            self.assertTrue(result["changed"])
            saved=json.loads(run("--git-dir",str(remote),"show","main:content/site.json"))
            self.assertEqual(saved["locales"]["tr"]["bio"],"Yerel yeni biyografi.")
            self.assertEqual(saved["locales"]["en"]["bio"],"Updated website biography.")
            self.assertEqual(saved["scholar"]["citations"],bot_data["scholar"]["citations"])
            self.assertEqual(saved,json.loads(content.read_text()))
            self.assertFalse(publish(repo,{str(remote)})["changed"])
