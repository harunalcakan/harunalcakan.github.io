"""Optional, best-effort Scholar snapshot refresh. The existing record is preserved on failure."""
import json,os,tempfile
from datetime import datetime,timezone
from build import ROOT,read_data,validate
def main():
    path=ROOT/"content/site.json"
    from scholarly import scholarly
    data=read_data(path);scholar_id=data["scholar"]["scholarId"]
    author=scholarly.fill(scholarly.search_author_id(scholar_id),sections=["basics","indices","counts"])
    if author.get("citedby") is None or author.get("hindex") is None:raise RuntimeError("Scholar returned incomplete metrics")
    snapshot=dict(data["scholar"])
    snapshot.update(source="google_scholar",updatedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),citations=int(author["citedby"]),hIndex=int(author["hindex"]))
    if author.get("i10index") is not None:snapshot["i10Index"]=int(author["i10index"])
    data["scholar"]=snapshot;validate(data)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as tmp:json.dump(data,tmp,ensure_ascii=False,indent=2);tmp.write("\n");name=tmp.name
    os.replace(name,path);print("Scholar snapshot updated:",snapshot["updatedAt"])
if __name__=="__main__":main()
