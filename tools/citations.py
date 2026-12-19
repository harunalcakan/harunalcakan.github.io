"""Weekly DOI-based Semantic Scholar snapshot; never replace a usable value on failure."""
from __future__ import annotations
import json, os, re, tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/"content/citation_metrics.json"
ENDPOINT="https://api.semanticscholar.org/graph/v1/paper/batch?fields=externalIds,citationCount"

def doi_key(url):
    try:
        parsed=urlsplit(url or "")
        if parsed.netloc.lower() not in ("doi.org","dx.doi.org"): return ""
        doi=unquote(parsed.path.lstrip("/")).strip().lower()
        return doi if re.fullmatch(r"10\.\d{4,9}/\S+",doi) else ""
    except (TypeError,ValueError):return ""

def load_cache(path=CACHE):
    try:
        data=json.loads(Path(path).read_text(encoding="utf-8"))
        return data["papers"] if isinstance(data.get("papers"),dict) else {}
    except (OSError, ValueError, KeyError, AttributeError):return {}

def usable(item):
    return (isinstance(item,dict) and type(item.get("count")) is int and item["count"]>=0
            and item.get("source")=="Semantic Scholar" and isinstance(item.get("updatedAt"),str)
            and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}",item["updatedAt"])))

def due(item,now):
    if not usable(item):return True
    try:return now.date()-datetime.strptime(item["updatedAt"],"%Y-%m-%d").date()>=timedelta(days=7)
    except ValueError:return True

def fetch(ids):
    headers={"Content-Type":"application/json","User-Agent":"Harun-Nalcakan-portfolio/1.0"}
    if os.environ.get("SEMANTIC_SCHOLAR_API_KEY"):headers["x-api-key"]=os.environ["SEMANTIC_SCHOLAR_API_KEY"]
    req=Request(ENDPOINT,data=json.dumps({"ids":["DOI:"+doi for doi in ids]}).encode(),headers=headers)
    with urlopen(req,timeout=25) as response:return json.load(response)

def refresh(articles,cache,fetcher=fetch,now=None):
    now=now or datetime.now(timezone.utc)
    result=dict(cache)
    ids=sorted({doi_key(p.get("doi_link")) for p in articles}-{""})
    pending=[doi for doi in ids if due(result.get(doi),now)]
    for offset in range(0,len(pending),100):
        batch=pending[offset:offset+100]
        try: records=fetcher(batch)
        except Exception as e:
            print("Citation refresh unavailable; retaining saved records:",type(e).__name__)
            continue
        if not isinstance(records,list):continue
        # Match DOI from structured response, never titles or list positions.
        for record in records:
            if not isinstance(record,dict):continue
            ext=record.get("externalIds")
            if not isinstance(ext,dict):continue
            raw=ext.get("DOI")
            doi=raw.strip().lower() if isinstance(raw,str) else ""
            count=record.get("citationCount")
            if doi in batch and type(count) is int and count>=0:
                result[doi]={"count":count,"source":"Semantic Scholar","updatedAt":now.date().isoformat()}
    return result

def main():
    from build import read_data
    previous=load_cache()
    updated=refresh(read_data()["publications"]["articles"],previous)
    if previous==updated:
        print("No citation snapshot changes.");return
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=CACHE.parent,delete=False) as f:
        json.dump({"papers":updated},f,ensure_ascii=False,indent=2,sort_keys=True);f.write("\n");name=f.name
    os.replace(name,CACHE);print("Citation snapshot updated.")
if __name__=="__main__":main()
