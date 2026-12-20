"""Publish maintained portfolio files from the editor, with automatic Git sync."""
import json
import os
import subprocess
from pathlib import Path

REMOTE_URLS = {
    "https://github.com/harunalcakan/harunalcakan.github.io.git",
    "https://github.com/harunalcakan/harunalcakan.github.io",
    "git@github.com:harunalcakan/harunalcakan.github.io.git",
}
# Only files belonging to this portfolio; unrelated local files are simply left alone.
PROJECT_FILES = {
    "README.md", "KULLANIM_TR.md", ".gitignore", ".github/workflows/pages.yml",
    "requirements.txt", "requirements-scholar.txt", "content/site.json",
    "content/legacy_snapshot.json", "media/og-card-original.png", "media/profile.jpg",
    "media/profile.png", "media/profile.webp", "media/cv-en.pdf", "media/cv-tr.pdf",
    "assets/style.css", "assets/site.js", "assets/theme.js", "assets/favicon.svg",
    "assets/restore.css", "assets/analytics.js", "tools/citations.py", "content/citation_metrics.json", "tests/test_metrics.py", "assets/DejaVu-LICENSE.txt", "assets/DejaVuSans.ttf",
    "assets/DejaVuSans-Bold.ttf", "tools/build.py", "tools/cv.py",
    "tools/editor.py", "tools/editor.html", "tools/editor.js", "tools/editor.css", "tools/visual-editor.js",
    "tools/publish.py", "tools/restore_legacy.py", "tools/update_scholar.py",
    "tools/browser_check.py", "tools/Portfolio_Yonetim.cmd", "tests/test_editor.py", "tests/test_portfolio.py",
    "tests/test_legacy_restore.py", "tests/test_publish.py",
}

def publish(root, allowed_remotes=REMOTE_URLS):
    root = Path(root).resolve()
    from build import build, validate
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    def git(*args, timeout=40, check=True):
        result = subprocess.run(["git", *args], cwd=root, env=env, text=True,
                                capture_output=True, timeout=timeout, check=False)
        if check and result.returncode:
            raise ValueError("Git işlemi tamamlanamadı: " + " ".join(args[:2]) + ". " +
                             (result.stderr.strip() or result.stdout.strip())[-1000:])
        return result
    if Path(git("rev-parse","--show-toplevel").stdout.strip()).resolve() != root:
        raise ValueError("Paneli kalıcı portfolyo deposundan açın.")
    if git("branch","--show-current").stdout.strip() != "main":
        raise ValueError("Portfolyonun main dalını açın.")
    for args in [("remote","get-url","origin"),("remote","get-url","--push","origin")]:
        if git(*args).stdout.strip() not in allowed_remotes:
            raise ValueError("GitHub adresi portfolyo deposuyla eşleşmiyor.")
    def rebuild():
        build(source=root/"content/site.json", media=root/"media", output=root/"public")

    # Initial code update and subsequent content changes use the same button.
    git("fetch","origin","main")
    changes=git("status","--porcelain=v1","--untracked-files=all","--no-renames","-z").stdout
    paths=sorted({entry[3:] for entry in changes.split("\0") if entry} & PROJECT_FILES)
    if paths:
        rebuild()
        git("add","-A","--",*paths)
        git("commit","--only","-m","Update portfolio from local editor","--",*paths)
    remote_before=git("rev-parse","origin/main").stdout.strip()

    def sync():
        """Merge remote changes, resolving the common Scholar-only overlap as JSON."""
        if git("merge-base","--is-ancestor","origin/main","HEAD",check=False).returncode == 0:
            return
        base=git("merge-base","HEAD","origin/main").stdout.strip()
        def data(ref):
            return json.loads(git("show",ref+":content/site.json").stdout)
        original=data(base); local=data("HEAD"); remote=data("origin/main")
        remote_other={k:v for k,v in remote.items() if k!="scholar"}
        base_other={k:v for k,v in original.items() if k!="scholar"}
        scholar_only=remote_other==base_other
        result=git("merge","--no-edit","origin/main",check=False)
        if result.returncode:
            conflict=set(git("diff","--name-only","--diff-filter=U").stdout.splitlines())
            if scholar_only and conflict=={"content/site.json"}:
                # Changes to academic records stay local; take updated Scholar
                # metrics unless the user explicitly edited those metrics.
                merged=dict(local)
                if local.get("scholar")==original.get("scholar"):
                    merged["scholar"]=remote["scholar"]
                validate(merged)
                (root/"content/site.json").write_text(json.dumps(merged,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
                git("add","content/site.json")
                git("commit","--no-edit")
            else:
                if git("rev-parse","-q","--verify","MERGE_HEAD",check=False).returncode==0:
                    git("merge","--abort")
                raise ValueError("GitHub'da aynı dosyalar eş zamanlı değiştirilmiş. Yerel kayıtlar korundu; çakışmanın çözülmesi gerekiyor.")
        rebuild()

    sync()
    if git("rev-parse","HEAD").stdout.strip()==git("rev-parse","origin/main").stdout.strip():
        return {"ok":True,"changed":False,"commit":git("rev-parse","--short","HEAD").stdout.strip()}
    # Retry once if the automated Scholar job pushes during our upload.
    result=git("push","origin","HEAD:main",timeout=90,check=False)
    if result.returncode:
        git("fetch","origin","main")
        if git("rev-parse","origin/main").stdout.strip()!=remote_before:
            sync()
            git("push","origin","HEAD:main",timeout=90)
        else:
            raise ValueError("GitHub gönderimi tamamlanamadı. Yerel kayıtlar duruyor; tekrar deneyin. "+result.stderr.strip()[-700:])
    return {"ok":True,"changed":True,"commit":git("rev-parse","--short","HEAD").stdout.strip()}
