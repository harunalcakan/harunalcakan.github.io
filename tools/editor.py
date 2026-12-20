"""Local-only no-code editor. Run from WSL: python tools/editor.py."""
from __future__ import annotations
import base64, io, json, os, secrets, shutil, tempfile, threading, webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from build import ROOT, build, validate, read_data
TOKEN=secrets.token_urlsafe(32)
LOCK=threading.Lock()
PORT=8765
MAX_BODY=35*1024*1024
CONTENT=ROOT/"content/site.json"; MEDIA=ROOT/"media"; PUBLIC=ROOT/"public"; BACKUPS=ROOT/".local-backups"
def current_assets():
    return {"profile":next((p.name for p in MEDIA.glob("profile.*") if p.suffix in [".jpg",".png",".webp"]),None),
            **{f"cv-{l}":(f"cv-{l}.pdf" if (MEDIA/f"cv-{l}.pdf").exists() else None) for l in ["en","tr"]}}
def upload_files(up,folder):
    if not isinstance(up,dict):raise ValueError("Invalid uploads")
    for key,item in up.items():
        if key not in ["profile","cv-en","cv-tr"]:raise ValueError("Unknown media field")
        if key=="profile":
            for ext in [".jpg",".png",".webp"]:(folder/("profile"+ext)).unlink(missing_ok=True)
        else:(folder/(key+".pdf")).unlink(missing_ok=True)
        if item is None:continue
        raw=base64.b64decode(item["data"],validate=True)
        if key=="profile":
            if len(raw)>8*1024*1024:raise ValueError("Photo max 8 MB")
            if raw.startswith(b"\xff\xd8\xff"):ext=".jpg"
            elif raw.startswith(b"\x89PNG\r\n\x1a\n"):ext=".png"
            elif raw[:4]==b"RIFF" and raw[8:12]==b"WEBP":ext=".webp"
            else:raise ValueError("Photo must be JPG, PNG or WebP")
            # Decode, orient and re-encode to remove EXIF/location metadata.
            from PIL import Image, ImageOps
            with Image.open(io.BytesIO(raw)) as image:
                if image.width*image.height>30_000_000:raise ValueError("Photo pixel count too large")
                image=ImageOps.exif_transpose(image)
                image.thumbnail((1200,1200))
                image=image.convert("RGB")
                buf=io.BytesIO()
                if ext==".jpg":image.save(buf,format="JPEG",quality=91)
                elif ext==".webp":image.save(buf,format="WEBP",quality=91)
                else:image.save(buf,format="PNG",optimize=True)
                raw=buf.getvalue()
        else:
            if len(raw)>10*1024*1024 or not raw.startswith(b"%PDF-"):raise ValueError("CV must be PDF (max 10 MB)")
            ext=".pdf"
        (folder/(key+ext)).write_bytes(raw)
def save(d,uploads):
    validate(d)
    with LOCK,tempfile.TemporaryDirectory(prefix="portfolio-",dir=ROOT) as tmp:
        temp=Path(tmp); new_media=temp/"media";shutil.copytree(MEDIA,new_media)
        new_data=temp/"site.json";new_data.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        upload_files(uploads,new_media)
        build(source=new_data,media=new_media,output=temp/"public")
        # Build succeeded. Store backup and swap on the same filesystem.
        backup=BACKUPS/datetime.now().strftime("%Y%m%d-%H%M%S-%f");backup.mkdir(parents=True)
        shutil.copy2(CONTENT,backup/"site.json");shutil.copytree(MEDIA,backup/"media")
        olddir=temp/"old-public"; oldmedia=temp/"old-media"
        try:
            MEDIA.rename(oldmedia);new_media.rename(MEDIA)
            if PUBLIC.exists():PUBLIC.rename(olddir)
            (temp/"public").rename(PUBLIC)
            os.replace(new_data,CONTENT)
        except Exception:
            if oldmedia.exists():
                if MEDIA.exists():shutil.rmtree(MEDIA)
                oldmedia.rename(MEDIA)
            if olddir.exists():
                if PUBLIC.exists():shutil.rmtree(PUBLIC)
                olddir.rename(PUBLIC)
            shutil.copy2(backup/"site.json",CONTENT)
            raise
        return str(backup.relative_to(ROOT))
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(PUBLIC),**kw)
    def allowed(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}",f"localhost:{PORT}")
    def reply(self,status,body,kind="application/json; charset=utf-8"):
        if isinstance(body,dict):body=json.dumps(body,ensure_ascii=False).encode()
        elif isinstance(body,str):body=body.encode()
        self.send_response(status);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(body)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if not self.allowed():return self.reply(403,{"error":"Local access only"})
        path=urlsplit(self.path).path
        if path=="/api/state":
            with LOCK:return self.reply(200,{"data":read_data(),"token":TOKEN,"assets":current_assets()})
        if path in ["/","/editor.js","/editor.css","/visual-editor.js"]:
            name="editor.html" if path=="/" else path[1:]
            types={"editor.html":"text/html","editor.js":"text/javascript","editor.css":"text/css","visual-editor.js":"text/javascript"}
            return self.reply(200,(ROOT/"tools"/name).read_bytes(),types[name]+"; charset=utf-8")
        if path=="/preview":self.send_response(302);self.send_header("Location","/preview/");self.end_headers();return
        if path.startswith("/preview/"):
            self.path=path[len("/preview"):]
            # Inject editor controls only into local HTML responses, never public files.
            target=Path(self.translate_path(self.path)).resolve()
            if target.is_dir():target=target/"index.html"
            if target.is_file() and target.suffix==".html" and target.is_relative_to(PUBLIC.resolve()):
                with LOCK:
                    html=target.read_text(encoding="utf-8")
                return self.reply(200,html.replace("</body>",'<script src="/visual-editor.js" defer></script></body>',1),"text/html; charset=utf-8")
            return super().do_GET()
        return self.reply(404,{"error":"Not found"})
    def list_directory(self,path):self.send_error(404);return None
    def do_POST(self):
        origin=self.headers.get("Origin")
        if not self.allowed() or (origin and origin not in [f"http://127.0.0.1:{PORT}",f"http://localhost:{PORT}"]) or not secrets.compare_digest(self.headers.get("X-Editor-Token",""),TOKEN):return self.reply(403,{"error":"Local editor session required"})
        if self.path not in ("/api/save","/api/publish"):return self.reply(404,{"error":"Not found"})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=MAX_BODY:return self.reply(413,{"error":"File payload too large"})
            payload=json.loads(self.rfile.read(size))
            if self.path=="/api/publish":
                if payload.get("confirm") is not True:raise ValueError("Yayınlama onayı gerekli.")
                from publish import publish
                with LOCK: result=publish(ROOT)
                return self.reply(200,result)
            report=save(payload["data"],payload.get("uploads",{}))
            return self.reply(200,{"ok":True,"backup":report,"assets":current_assets()})
        except Exception as e:return self.reply(400,{"error":str(e)})
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--port",type=int,default=8765);parser.add_argument("--open",action="store_true");args=parser.parse_args();PORT=args.port
    if not PUBLIC.exists():build()
    server=ThreadingHTTPServer(("127.0.0.1",PORT),Handler)
    url=f"http://127.0.0.1:{PORT}/";print(f"Local portfolio editor: {url}\nStop with Ctrl+C. Use the editor's publish button to update GitHub.",flush=True)
    if args.open:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
