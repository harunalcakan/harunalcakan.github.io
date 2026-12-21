"""Build the bilingual static portfolio; only public/ is deployed."""
from __future__ import annotations
import argparse, html, json, re, shutil, tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from citations import doi_key, load_cache, usable
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "tr")
PAGES = ("index", "about", "research", "publications", "software", "contact", "cv", "notes")
LABEL = {
    "en": dict(index="Home", about="About", research="Research", publications="Publications", software="Software", contact="Contact", cv="Academic CV", notes="Reading notes", download="Download CV", print="Print / save PDF", methods="Methods & tools", projects="Research projects", thesis="MSc thesis", education="Education", work="Academic experience", teaching="Teaching", skills="Research methods", comp="Computational", exp="Experimental", tools="Software", articles="Peer-reviewed articles", conferences="Conference contributions", dev="In development", released="Released", draft="Concept stage", selected="Selected publications", areas="Research Interests & Experience", allpub="All publications", detail="Explore research", profile="Academic profiles", research_focus="Current research focus", no_notes="No reading notes have been published yet.", notes_intro="Notes from my scientific reading.", software_intro="Scientific software projects for molecular modeling and simulation workflows. Development status is shown explicitly; no public release is implied.", contact_intro="For research collaboration, academic enquiries and scientific software discussions, please contact me by email.", theme="Switch color theme", menu="Toggle navigation", skip="Skip to content", cvintro="Academic profile generated from the portfolio's maintained records.", site_updated="Site", note="Development status", links="Profiles", doi="DOI", status="Status", last="As of", scholar="Google Scholar snapshot", paper_count="Peer-reviewed articles", conf_count="Conference contributions", editorial="Academic and research profile"),
    "tr": dict(index="Ana sayfa", about="Hakkımda", research="Araştırma", publications="Yayınlar", software="Yazılımlar", contact="İletişim", cv="Akademik CV", notes="Okuma notları", download="CV indir", print="Yazdır / PDF kaydet", methods="Yöntemler ve araçlar", projects="Araştırma projeleri", thesis="Yüksek lisans tezi", education="Eğitim", work="Akademik deneyim", teaching="Öğretim", skills="Araştırma yöntemleri", comp="Hesaplamalı", exp="Deneysel", tools="Yazılımlar", articles="Hakemli makaleler", conferences="Konferans katkıları", dev="Geliştirme aşamasında", released="Yayımlandı", draft="Fikir aşaması", selected="Seçili yayınlar", areas="Araştırma İlgi Alanları ve Deneyimi", allpub="Tüm yayınlar", detail="Araştırmaları incele", profile="Akademik profiller", research_focus="Güncel araştırma odağı", no_notes="Henüz okuma notu yayımlanmadı.", notes_intro="Bilimsel literatür okumalarımdan notlar.", software_intro="Moleküler modelleme ve simülasyon iş akışlarına yönelik bilimsel yazılım projeleri. Geliştirme durumları açıkça belirtilmiştir; kamuya açık sürüm yayımlandığı anlamına gelmez.", contact_intro="Araştırma iş birlikleri, akademik konular ve bilimsel yazılım üzerine iletişim için e-posta ile ulaşabilirsiniz.", theme="Renk temasını değiştir", menu="Menüyü aç/kapat", skip="İçeriğe geç", cvintro="Portfolyoda tutulan kayıtlardan oluşturulan akademik özgeçmiş.", site_updated="Site", note="Geliştirme durumu", links="Profiller", doi="DOI", status="Durum", last="Veri tarihi", scholar="Google Scholar verisi", paper_count="Hakemli makale", conf_count="Konferans katkısı", editorial="Akademik ve araştırma profili")
}
# Keep zero-valued metrics visible rather than treating 0 as an empty field.
def esc(x): return html.escape(str("" if x is None else x), quote=True)
for _lang, _extra in {
    "en": dict(citations="Total citations", recorded="Recorded citations", citation_note="Per-article counts are saved records, not live citation totals.", hardware="Hardware & laboratory infrastructure", ideas="Digital ideas", ideas_intro="Concept-stage ideas for scientific workflows; not released software.", thesis_type="Degree", thesis_lang="Language", thesis_subject="Subject", notes_all="All reading notes", i10="i10-index", as_recorded="Status recorded"),
    "tr": dict(citations="Toplam atıf", recorded="Kayıtlı atıf", citation_note="Makale bazındaki sayılar kayıtlı verilerdir; canlı atıf toplamları değildir.", hardware="Donanım ve laboratuvar altyapısı", ideas="Dijital fikirler", ideas_intro="Bilimsel iş akışları için fikir aşamasındaki projeler; yayımlanmış yazılımlar değildir.", thesis_type="Derece", thesis_lang="Dil", thesis_subject="Konu", notes_all="Tüm okuma notları", i10="i10-index", as_recorded="Durum kayıt tarihi")
}.items(): LABEL[_lang].update(_extra)
def safe_url(x):
    if not isinstance(x,str): return ""
    p=urlsplit(x)
    return x if p.scheme in ("https","http") and p.netloc and not any(c in x for c in '\r\n') else ""
# Only these page sections are hideable; the source records remain intact.
VISUAL_SECTIONS={
    "index":("research_focus","notes","news","selected","contact"),
    "about":("work","education","thesis","teaching"),
    "research":("areas","projects","methods","interests"),
    "contact":("profile",),
}
VISUAL_SECTION_IDS={f"{p}:{k}" for p,keys in VISUAL_SECTIONS.items() for k in keys}
def visual_section_id(lang,page,title):
    t=LABEL[lang]
    extras={"news":("News" if lang=="en" else "Haberler"),
            "interests":("Research interests" if lang=="en" else "Araştırma ilgileri")}
    for key in VISUAL_SECTIONS.get(page,()):
        if title==extras.get(key,t.get(key)):
            return f"{page}:{key}"
    return ""
VISUAL_BUTTON_IDS={
    "index:download","index:research","index:notes","index:allpub","index:email",
    "about:download","about:cv","publications:articles","publications:conferences",
    "publications:scholar","contact:email","cv:download","cv:print",
}
def valid_button_url(value):
    if not isinstance(value,str) or not value or re.search(r"[\s\\\x00-\x1f]",value):return False
    if safe_url(value):return True
    if re.fullmatch(r"mailto:[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+",value):return True
    if value in ("#articles","#conferences"):return True
    return bool(re.fullmatch(r"(?:index|about|research|publications|software|notes|contact|cv)\.html|(?:\.\./)?assets/cv/harun-nalcakan-cv-(?:en|tr)\.pdf",value))
def validate(d):
    if not isinstance(d,dict) or set(d.get("locales",{})) != set(LANGS): raise ValueError("English and Turkish locale records required.")
    s=d["site"]
    if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",s.get("goatcounterCode","")) and s.get("goatcounterCode"): raise ValueError("GoatCounter site kodu yalnız küçük harf, rakam ve tire olabilir.")
    if s.get("publicVisitCounter","off") not in ("on","off"): raise ValueError("Ziyaretçi sayacı seçimi geçersiz.")
    if not safe_url(s["baseUrl"]) or urlsplit(s["baseUrl"]).scheme!="https": raise ValueError("Site base URL must be HTTPS.")
    if not s["name"].strip() or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+",s["email"]): raise ValueError("Valid name and email required.")
    for lang in LANGS:
        l=d["locales"][lang]
        l.setdefault("aboutBio","")
        if not isinstance(l["aboutBio"],str): raise ValueError(f"{lang}: Hakkımda metni yazı olmalıdır.")
        for field in ("homeContactIntro","contactIntro"):
            l.setdefault(field,LABEL[lang]["contact_intro"])
            if not isinstance(l[field],str):raise ValueError(f"{lang}: İletişim metni yazı olmalıdır.")
        overrides=l.setdefault("buttonOverrides",{})
        if not isinstance(overrides,dict):raise ValueError("Buton ayarları geçersiz.")
        for key,record in overrides.items():
            if key not in VISUAL_BUTTON_IDS or not isinstance(record,dict) or set(record)-{"label","url","hidden"}:
                raise ValueError("Buton ayarı geçersiz.")
            if "label" in record and not isinstance(record["label"],str):raise ValueError("Buton metni geçersiz.")
            if "hidden" in record and type(record["hidden"]) is not bool:raise ValueError("Buton görünürlüğü geçersiz.")
            if "url" in record and (key=="cv:print" or not valid_button_url(record["url"])):
                raise ValueError("Buton bağlantısı geçersiz. HTTPS, mailto veya mevcut sayfa adresi kullanın.")
        method_labels=l.setdefault("methodLabels",{})
        if not isinstance(method_labels,dict) or set(method_labels)-{"heading","computational","experimental","software","hardware"} or any(not isinstance(v,str) for v in method_labels.values()):
            raise ValueError("Invalid method labels")
        methods=l["methods"]
        for k in ("computational","experimental","software","hardware"):
            methods.setdefault(k,[])
            if not isinstance(methods[k],list) or any(not isinstance(v,str) for v in methods[k]):raise ValueError("Invalid method list")
        hidden=l.setdefault("hiddenSections",[])
        if not isinstance(hidden,list) or any(not isinstance(k,str) or k not in VISUAL_SECTION_IDS for k in hidden):
            raise ValueError("Gizli bölüm seçimi geçersiz.")
        for k in ("title","lead","bio","affiliation"):
            if not isinstance(l[k],str) or not l[k].strip(): raise ValueError(f"{lang}: {k} required")
        for k in ("education","workExperience","teaching","projects","researchAreas","literatureNotes","news"):
            if not isinstance(l[k],list): raise ValueError(f"{lang}: {k} must be list")
        for a in l["researchAreas"]:
            if not re.fullmatch(r"[a-zA-Z0-9-]+",a["id"]): raise ValueError("Invalid research area identifier")
        ids=[a["id"] for a in l["researchAreas"]]
        if len(ids)!=len(set(ids)): raise ValueError("Duplicate research area ID")
    for k in ("articles","conferences"):
        if not isinstance(d["publications"][k],list): raise ValueError("Publication list required")
        for p in d["publications"][k]:
            if not p["title"].strip() or not 1900<=int(p["year"])<=2100: raise ValueError("Publication title/year required")
            if p.get("doi_link") and not safe_url(p["doi_link"]): raise ValueError("Invalid publication link")
    for sw in d["software"]:
        if sw["status"] not in ("development","released","draft") or not sw["name"].strip(): raise ValueError("Invalid software name/status")
        if sw.get("link") and not safe_url(sw["link"]): raise ValueError("Invalid software link")
        # Software descriptions are optional in either language.
        # A missing translation must never prevent saving unrelated sections.
    if s.get("accent","teal") not in ("teal","blue","violet"): raise ValueError("Invalid accent")
    return d
def read_data(path=ROOT/"content/site.json"): return validate(json.loads(path.read_text(encoding="utf-8")))
def rel(lang,page):
    return ("../" if lang=="tr" else "") + ("tr/" if lang=="tr" else "") + ("index.html" if page=="index" else page+".html")
def local(page): return ("index.html" if page=="index" else page+".html")
def canonical(base,lang,page):
    return base.rstrip("/") + ("/tr/" if lang=="tr" else "/") + ("" if page=="index" else page+".html")
def a(url,text,cls="",new=False):
    return f'<a href="{esc(url)}"'+(f' class="{cls}"' if cls else "")+(' target="_blank" rel="noopener noreferrer"' if new else "")+f'>{esc(text)}</a>'
def external(url,text,cls=""):
    return a(safe_url(url),text,cls,True) if safe_url(url) else ""
def visual_button(l,key,url,label,cls="button secondary"):
    override=l.get("buttonOverrides",{}).get(key,{})
    if override.get("hidden"):return ""
    label=override.get("label","").strip() or label
    if key=="cv:print":
        return f'<button data-visual-button="{key}" class="{cls}" id="print-cv" type="button">{esc(label)}</button>'
    url=override.get("url",url)
    if not valid_button_url(url):return ""
    return a(url,label,cls,bool(safe_url(url))).replace("<a ",f'<a data-visual-button="{key}" ',1)
def chips(items): return '<ul class="chips">'+''.join(f'<li>{esc(x)}</li>' for x in items if str(x).strip())+'</ul>'
def heading(title,desc=""): return f'<header class="page-head"><h1>{esc(title)}</h1>'+ (f'<p class="lead">{esc(desc)}</p>' if desc else "")+'</header>'
def sec(title,body,cls=""):
    return f'<section class="section {cls}"><h2>{esc(title)}</h2>{body}</section>' if body else ""
def timeline(items,role):
    return '<div class="timeline">'+''.join(f'<article><div class="date">{esc(i.get("year"))}</div><div><h3>{esc(i.get(role))}</h3><p class="muted">{esc(i.get("institution"))}</p>'+ (f'<p>{esc(i["description"])}</p>' if i.get("description") else "")+'</div></article>' for i in items)+'</div>' if items else ""
def link_list(d):
    names={"orcid":"ORCID","googleScholar":"Google Scholar","researchgate":"ResearchGate","github":"GitHub","linkedin":"LinkedIn"}
    return '<div class="profile-links">'+''.join(external(d["site"]["links"].get(k),v,"profile-link") for k,v in names.items())+'</div>'
def pub_item(p,lang="en",locale=None,meta=False,citation_metrics=None,article=False):
    t=LABEL[lang]; title=p["title"]; url=p.get("doi_link") or p.get("link") or p.get("researchgate_link")
    badges=[]; citation=""
    if meta:
        if p.get("journal"): badges.append(p["journal"])
        if article:
            current=(citation_metrics or {}).get(doi_key(p.get("doi_link")))
            if usable(current):
                label=("Citations" if lang=="en" else "Atıf")+f': {current["count"]}'
                detail=f'Semantic Scholar · {current["updatedAt"]}'
            elif p.get("citations") not in (None,""):
                label=f'{t["recorded"]}: {p["citations"]}';detail="Saved record" if lang=="en" else "Kayıtlı veri"
            else:
                label="Citations: —" if lang=="en" else "Atıf: —";detail="Awaiting data" if lang=="en" else "Veri bekleniyor"
            citation=f'<div class="citation-badge"><strong>{esc(label)}</strong><small>{esc(detail)}</small></div>'
        if p.get("researchArea"):
            area=next((x for x in (locale or {}).get("researchAreas",[]) if x["id"]==p["researchArea"]),None)
            if area: badges.append(area["title"])
    return '<article class="pub"><h3>'+ (external(url,title) if safe_url(url) else esc(title))+'</h3><p class="muted">'+esc(p.get("apa_citation",p.get("venue","")))+'</p>'+ (f'<p class="pub-link">{external(url,"DOI ↗")}</p>' if safe_url(url) and p.get("doi_link") else "")+(f'<div class="publication-metadata">{citation}<div class="pub-badges">{chips(badges)}</div></div>' if citation or badges else "")+'</article>'
def pub_groups(items,lang,locale,citation_metrics=None,article=False):
    years=sorted({int(x["year"]) for x in items},reverse=True)
    return ''.join(f'<div class="year-block"><h3 class="year">{year}</h3><div>'+''.join(pub_item(p,lang,locale,True,citation_metrics,article) for p in items if int(p["year"])==year)+'</div></div>' for year in years)
def scholar_note(d,lang,full=False):
    t=LABEL[lang]; scholar=d.get("scholar",{})
    if not scholar.get("updatedAt"): return ""
    values=[]
    if full:
        for key,label in (("citations",t["citations"]),("hIndex","h-index"),("i10Index","i10-index")):
            if scholar.get(key) is not None: values.append(f'{esc(label)}: {esc(scholar[key])}')
    values.append(f'{t["scholar"]} · {t["last"]}: {esc(scholar["updatedAt"][:10])}')
    link=external(d["site"]["links"].get("googleScholar"),"Google Scholar ↗")
    if link: values.append(link)
    return '<p class="small muted scholar-note">'+' · '.join(values)+'</p>'
def summary_metrics(d,lang):
    t=LABEL[lang]; pub=d["publications"]; scholar=d.get("scholar",{})
    values=[(len(pub["articles"]),t["paper_count"]),(len(pub["conferences"]),t["conf_count"])]
    if scholar.get("updatedAt"):
        for key,label in (("citations",t["citations"]),("hIndex","h-index")):
            if scholar.get(key) is not None:values.append((scholar[key],label))
    values.append((sum(x["status"]!="draft" for x in d["software"]),t["software"]))
    return '<div class="summary-strip restored-metrics">'+''.join(f'<div><strong>{esc(value)}</strong><span>{esc(label)}</span></div>' for value,label in values)+'</div>'+scholar_note(d,lang)
def digital_ideas(d,lang):
    t=LABEL[lang]
    cards=''.join(f'<article class="panel"><span class="status draft">{t["draft"]}</span><h3>{esc(x["name"])}</h3><p>{esc(x[lang]["description"])}</p>'+ (chips(x[lang]["features"]) if x[lang].get("features") else "")+external(x.get("link"),"Project ↗" if lang=="en" else "Proje ↗","text-link")+'</article>' for x in d["software"] if x["status"]=="draft")
    return sec(t["ideas"],f'<p class="muted ideas-intro">{t["ideas_intro"]}</p><div class="idea-grid">{cards}</div>') if cards else ""
def notes_list(notes,lang):
    return ''.join(f'<article class="pub"><h3>{esc(n["title"])}</h3><p>{esc(n.get("summary"))}</p><p class="small muted">{esc(n.get("date"))} {external(n.get("link"),"Source ↗" if lang=="en" else "Kaynak ↗")}</p></article>' for n in notes)
def profile_photo(d,media,prefix):
    for suffix in (".jpg",".png",".webp"):
        p=media/("profile"+suffix)
        if p.is_file():
            return f'<img class="portrait" src="{prefix}assets/images/{p.name}" alt="{esc(d["site"]["name"])}" width="256" height="256">'
    initials="".join(x[0] for x in d["site"]["name"].split() if x)[:2].upper()
    return f'<div class="portrait monogram" aria-hidden="true">{esc(initials)}</div>'
def content(d,lang,page,media):
    l=d["locales"][lang]; t=LABEL[lang]; pub=d["publications"]; prefix="../" if lang=="tr" else ""; s=d["site"]
    def visible_sec(title,body,cls="",section_key=None):
        key=section_key or visual_section_id(lang,page,title)
        if key and key in l.get("hiddenSections",[]):return ""
        result=sec(title,body,cls)
        return result.replace("<section ",f'<section data-visual-section="{key}" ',1) if key and result else result
    cvlink=prefix+f"assets/cv/harun-nalcakan-cv-{lang}.pdf"
    download=visual_button(l,page+":download",cvlink,t["download"],"button primary")
    if page=="index":
        cards=''.join(f'<a class="area-card" href="research.html#{esc(r["id"])}"><h3>{esc(r["title"])}</h3><p>{esc(r["description"])}</p><span class="arrow" aria-hidden="true">↗</span></a>' for r in l["researchAreas"])
        home=f'<section class="hero"><div class="hero-main"><p class="eyebrow">{esc(l["title"])}</p><h1>{esc(s["name"])}</h1><p class="hero-lead">{esc(l["lead"])}</p><p class="bio">{esc(l["bio"])}</p><div class="actions">{download}{visual_button(l,"index:research","research.html",t["detail"])}</div></div><aside class="profile-card">{profile_photo(d,media,prefix)}<p class="affiliation">{esc(l["affiliation"])}</p><p class="muted">{esc(l["location"])}</p>{link_list(d)}</aside></section>'
        metrics=summary_metrics(d,lang)
        recent=l["literatureNotes"][:3]
        notes_preview=visible_sec(t["notes"],f'<p class="muted">{esc(l.get("notesIntro",t["notes_intro"]))}</p>'+notes_list(recent,lang)+visual_button(l,"index:notes","notes.html",t["notes_all"]+" →","text-link")) if recent else ""
        news = l.get("news",[]); updates = visible_sec("News" if lang=="en" else "Haberler", "".join(f'<article class="pub"><h3>{esc(n.get("title"))}</h3><p class="muted">{esc(n.get("date"))}</p><p>{esc(n.get("summary"))}</p>{external(n.get("link"),"↗")}</article>' for n in news)) if news else ""
        intro=l.get("homeContactIntro",t["contact_intro"])
        contact_text=f'<p>{esc(intro)}</p>' if intro.strip() else ""
        return home+metrics+updates+notes_preview+visible_sec(t["research_focus"],f'<p class="focus">{esc(l["focus"])}</p><div class="areas">{cards}</div>')+visible_sec(t["selected"],''.join(pub_item(x,lang,l) for x in sorted(pub["articles"],key=lambda p:int(p["year"]),reverse=True)[:3])+visual_button(l,"index:allpub","publications.html",t["allpub"]+" →","text-link"))+visible_sec(t["contact"],f'<div class="contact-banner" id="contact">{contact_text}{visual_button(l,"index:email","mailto:"+s["email"],s["email"])}</div>')
    if page=="about":
        thesis=l["thesis"]; details=" · ".join(f'{t[label]}: {esc(thesis[key])}' for key,label in (("type","thesis_type"),("language","thesis_lang"),("subject","thesis_subject")) if thesis.get(key))
        about_bio=f'<p class="lead about-bio">{esc(l["aboutBio"])}</p>' if l.get("aboutBio","").strip() else ""
        return heading(t["about"])+about_bio+f'<div class="actions">{download}{visual_button(l,"about:cv","cv.html",t["cv"])}</div>'+visible_sec(t["work"],timeline(l["workExperience"],"role"))+visible_sec(t["education"],timeline(l["education"],"degree"))+visible_sec(t["thesis"],f'<article class="panel"><h3>{esc(thesis["title"])}</h3><p class="muted">{esc(thesis["institution"])} · {esc(thesis["year"])}</p><p class="small muted">{details}</p></article>')+visible_sec(t["teaching"],chips([x["course"] for x in l["teaching"]]))
    if page=="research":
        areas=''.join(f'<article class="panel research-area" id="{esc(r["id"])}"><h3>{esc(r["title"])}</h3><p>{esc(r["description"])}</p><div class="topics">'+''.join(f'<div><h4>{esc(x["title"])}</h4><p>{esc(x["description"])}</p></div>' for x in r.get("topics",[]))+'</div></article>' for r in l["researchAreas"])
        projects=''.join(f'<article class="pub"><p class="eyebrow">{esc(p["code"])} · {esc(p["role"])}</p><h3>{esc(p["title"])}</h3><p class="muted">{esc(p["type"])} · {esc(p["period"])}'+(f' · {esc(p["status"])}'+(f' ({t["as_recorded"]}: {esc(p["statusAsOf"])})' if p.get("statusAsOf") else "") if p.get("status") else "")+'</p></article>' for p in l["projects"])
        ml=l.get("methodLabels",{})
        methods='<div class="method-grid">'+''.join(f'<article class="panel"><h3>{esc(ml.get(key) or t[label])}</h3>{chips(l["methods"].get(key,[]))}</article>' for label,key in [("comp","computational"),("exp","experimental"),("tools","software"),("hardware","hardware")] if any(x.strip() for x in l["methods"].get(key,[])))+'</div>'
        return heading(t["research"],l["focus"])+visible_sec(t["areas"],areas)+visible_sec(t["projects"],projects)+visible_sec(ml.get("heading") or t["methods"],methods,section_key="research:methods")+visible_sec("Research interests" if lang=="en" else "Araştırma ilgileri",chips(l["researchInterests"]) if any(str(x).strip() for x in l["researchInterests"]) else "")
    if page=="publications":
        metric=scholar_note(d,lang,True)
        citation_note=f'<p class="small muted">{esc("Article citations: Semantic Scholar, updated weekly when available. Saved records remain visible if a refresh fails." if lang=="en" else "Makale atıfları: Semantic Scholar, erişilebildiğinde haftalık güncelleme. Veri alınamazsa kayıtlı değerler gösterilir.")}</p>'
        return heading(t["publications"])+f'<div class="actions">{visual_button(l,"publications:articles","#articles",t["articles"])}{visual_button(l,"publications:conferences","#conferences",t["conferences"])}{visual_button(l,"publications:scholar",s["links"].get("googleScholar"),"Google Scholar ↗")}</div><section id="articles" class="section"><h2>{t["articles"]} <span class="count">{len(pub["articles"])}</span></h2>{citation_note}{pub_groups(pub["articles"],lang,l,d.get("_citation_metrics",{}),True)}</section><section id="conferences" class="section"><h2>{t["conferences"]} <span class="count">{len(pub["conferences"])}</span></h2>{pub_groups(pub["conferences"],lang,l)}</section>'+metric
    if page=="software":
        # Uniform software cards, including concept-stage projects.
        items=[]
        for x in d["software"]:
            label=t[{"development":"dev","released":"released","draft":"draft"}[x["status"]]]
            acronym=f'<p class="small muted">{esc(x["acronym"])}</p>' if x.get("acronym") else ""
            description=f'<p>{esc(x[lang]["description"])}</p>' if x[lang].get("description","").strip() else ""
            features=chips(x[lang]["features"]) if x[lang].get("features") else ""
            link=external(x.get("link"),"Project ↗" if lang=="en" else "Proje ↗","text-link")
            items.append(f'<article class="software-card"><div class="software-top"><span class="status {esc(x["status"])}">{esc(label)}</span></div><h2>{esc(x["name"])}</h2>{acronym}{description}{features}{link}</article>')
        return heading(t["software"],t["software_intro"])+(f'<div class="software-grid">{"".join(items)}</div>' if items else "")
    if page=="contact":
        return heading(t["contact"],l.get("contactIntro",t["contact_intro"]).strip())+f'<div class="panel contact-card"><h2>{esc(s["name"])}</h2><p>{esc(l["title"])}</p><p class="muted">{esc(l["affiliation"])} · {esc(l["location"])}</p><p class="email">{visual_button(l,"contact:email","mailto:"+s["email"],s["email"],"")}</p></div>'+visible_sec(t["profile"],link_list(d))
    if page=="cv":
        return heading(t["cv"],t["cvintro"])+f'<div class="actions no-print">{download}{visual_button(l,"cv:print",None,t["print"])}</div><article class="cv-sheet"><h2>{esc(s["name"])}</h2><p>{esc(l["title"])}<br>{esc(l["affiliation"])}<br>{esc(s["email"])}</p>'+visible_sec(t["education"],timeline(l["education"],"degree"))+visible_sec(t["work"],timeline(l["workExperience"],"role"))+visible_sec(t["teaching"],chips([x["course"] for x in l["teaching"]]))+visible_sec(t["thesis"], f'<p>{esc(l["thesis"]["title"])} ({esc(l["thesis"]["year"])})</p>')+visible_sec(t["projects"],''.join(f'<article class="pub"><h3>{esc(x["code"])} · {esc(x["role"])}</h3><p>{esc(x["title"])}</p><p class="muted">{esc(x["period"])}</p></article>' for x in l["projects"]))+visible_sec(t["software"],''.join(f'<article class="pub"><h3>{esc(x["name"])} · {t[{"development":"dev","released":"released"}[x["status"]]]}</h3><p>{esc(x[lang]["description"])}</p></article>' for x in d["software"] if x["status"]!="draft"))+visible_sec(t["articles"],''.join(pub_item(p,lang,l) for p in pub["articles"]))+visible_sec(t["conferences"],''.join(pub_item(p,lang,l) for p in pub["conferences"]))+visible_sec(t["methods"],chips(l["methods"]["computational"]+l["methods"]["experimental"]+l["methods"]["software"]))+'</article>'
    notes=l["literatureNotes"]; return heading(t["notes"],l.get("notesIntro",t["notes_intro"]))+(notes_list(notes,lang) if notes else f'<p class="muted">{esc(l.get("notesEmpty",t["no_notes"]))}</p>')

def analytics_markup(d,lang,prefix):
    site=d["site"];code=site.get("goatcounterCode","")
    if not code:return "", "", ""
    base=urlsplit(site["baseUrl"]);origin=f"{base.scheme}://{base.netloc}"
    settings=f' data-analytics-code="{esc(code)}" data-analytics-origin="{esc(origin)}"'
    script=f'<script src="{prefix}assets/analytics.js" defer></script>'
    label="Site visits" if lang=="en" else "Site ziyaretleri"
    counter=f'<span class="visit-counter" id="visit-counter" hidden>{esc(label)}: <strong id="visit-count">—</strong></span>' if site.get("publicVisitCounter")=="on" else ""
    return settings,script,counter
def render(d,lang,page,media):
    l=d["locales"][lang]; t=LABEL[lang]; s=d["site"]; base=s["baseUrl"]; p="../" if lang=="tr" else ""; other="tr" if lang=="en" else "en"; otherurl=("tr/" if lang=="en" else "../")+local(page)
    title=s["name"]+" — "+(l["title"] if page=="index" else t[page]); description=l["bio"] if page=="index" else f'{t[page]} — {s["name"]}. {l["lead"]}.'
    nav=["index","about","research","publications","software","notes","contact"]
    nav_links=''.join(f'<a href="{local(x)}"'+(' aria-current="page"' if page==x else '')+f'>{t[x]}</a>' for x in nav)
    absurl=canonical(base,lang,page); og=base.rstrip("/")+"/assets/images/og-card.png"
    schema={"@context":"https://schema.org","@graph":[{"@type":"Person","@id":base.rstrip("/")+"/#person","name":s["name"],"jobTitle":l["title"],"url":base,"affiliation":{"@type":"Organization","name":l["affiliation"]},"sameAs":[v for v in s["links"].values() if safe_url(v)]},{"@type":"WebPage","name":title,"url":absurl,"inLanguage":lang,"about":{"@id":base.rstrip("/")+"/#person"}}]}
    if page=="publications":
        schema["@graph"] += [{"@type":"ScholarlyArticle","name":x["title"],"datePublished":str(x["year"]),"url":safe_url(x.get("doi_link",""))} for x in d["publications"]["articles"] if safe_url(x.get("doi_link",""))]
    schema_json=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")
    noindex='<meta name="robots" content="noindex">' if page=="notes" and not l["literatureNotes"] else ""
    analytics_attr,analytics_script,visit_counter=analytics_markup(d,lang,p)
    return f'''<!doctype html>
<html lang="{lang}" data-accent="{esc(s.get("accent","teal"))}"{analytics_attr}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(description)}">{noindex}
<link rel="canonical" href="{esc(absurl)}"><link rel="alternate" hreflang="en" href="{esc(canonical(base,"en",page))}"><link rel="alternate" hreflang="tr" href="{esc(canonical(base,"tr",page))}"><link rel="alternate" hreflang="x-default" href="{esc(canonical(base,"en",page))}">
<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{esc(absurl)}"><meta property="og:image" content="{esc(og)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(description)}"><meta name="twitter:image" content="{esc(og)}"><script type="application/ld+json">{schema_json}</script>
<link rel="icon" href="{p}assets/favicon.svg" type="image/svg+xml"><script src="{p}assets/theme.js"></script><link rel="stylesheet" href="{p}assets/style.css"><link rel="stylesheet" href="{p}assets/restore.css"><script src="{p}assets/site.js" defer></script>{analytics_script}</head>
<body><a class="skip" href="#main">{t["skip"]}</a><header class="topbar"><div class="nav-shell"><a class="brand" href="index.html">{esc(s["name"])}<span class="cursor" aria-hidden="true">_</span></a><nav id="navigation" aria-label="{t["menu"]}">{nav_links}</nav><div class="switches"><a class="lang-switch" hreflang="{other}" lang="{other}" href="{otherurl}" aria-label="{'Türkçe' if lang=='en' else 'English'}"><span class="{'active' if lang=='en' else ''}">EN</span><span class="{'active' if lang=='tr' else ''}">TR</span></a><button class="theme-toggle" type="button" id="theme-toggle" aria-label="{t["theme"]}"><span id="theme-icon" aria-hidden="true">◐</span></button><button class="menu-toggle" id="menu-toggle" type="button" aria-controls="navigation" aria-expanded="false" aria-label="{t["menu"]}">☰</button></div></div></header>
<main id="main" class="container {'cv-page' if page=='cv' else ''}">{content(d,lang,page,media)}</main>
<footer><div class="container footer-inner"><span>© {date.today().year} {esc(s["name"])}</span><span>{a("mailto:"+s["email"],s["email"])}</span><span>{a("cv.html",t["cv"])} · {a("contact.html",t["contact"])}</span>{visit_counter}</div></footer></body></html>'''
def build(source=ROOT/"content/site.json", media=ROOT/"media", output=ROOT/"public"):
    d=read_data(source); d["_citation_metrics"]=load_cache(); output=Path(output); output.mkdir(parents=True,exist_ok=True)
    for lang in LANGS:
        folder=output/("tr" if lang=="tr" else ""); folder.mkdir(exist_ok=True)
        for page in PAGES: (folder/local(page)).write_text(render(d,lang,page,media),encoding="utf-8")
        for old,target in (("portfolio","research"),("projects","research"),("tools","software")):
            (folder/local(old)).write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={local(target)}"><link rel="canonical" href="{esc(canonical(d["site"]["baseUrl"],lang,target))}"><title>{esc(LABEL[lang][target])}</title></head><body><a href="{local(target)}">{esc(LABEL[lang][target])}</a></body></html>',encoding="utf-8")
    asset=output/"assets"; asset.mkdir(exist_ok=True); (asset/"images").mkdir(exist_ok=True); (asset/"cv").mkdir(exist_ok=True)
    for name in ["style.css","restore.css","site.js","analytics.js","theme.js","favicon.svg"]: shutil.copy2(ROOT/"assets"/name,asset/name)
    shutil.copy2(media/"og-card-original.png",asset/"images/og-card.png")
    for ext in (".jpg",".png",".webp"):
        src=media/("profile"+ext); dest=asset/"images"/src.name
        if src.exists(): shutil.copy2(src,dest)
        elif dest.exists(): dest.unlink()
    from cv import generate_cv
    for lang in LANGS:
        custom=media/f"cv-{lang}.pdf"; dest=asset/"cv"/f"harun-nalcakan-cv-{lang}.pdf"
        if custom.exists(): shutil.copy2(custom,dest)
        else: generate_cv(d,lang,dest)
    shutil.copy2(asset/"cv"/"harun-nalcakan-cv-en.pdf",asset/"cv"/"harun-nalcakan-cv.pdf")
    base=d["site"]["baseUrl"].rstrip("/")
    urls=[canonical(base,lang,page) for lang in LANGS for page in PAGES if page!="notes" or d["locales"][lang]["literatureNotes"]]
    (output/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{xml_escape(u)}</loc></url>' for u in urls)+'</urlset>',encoding="utf-8")
    (output/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n",encoding="utf-8")
    (output/".nojekyll").touch()
    (output/"404.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found</title><link rel="stylesheet" href="/assets/style.css"></head><body><main class="container"><h1>Page not found</h1><p><a href="{esc(base)}/">Return to the homepage</a> · <a href="{esc(base)}/tr/">Ana sayfa</a></p></main></body></html>',encoding="utf-8")
    return output
if __name__=="__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--output",type=Path,default=ROOT/"public"); args=parser.parse_args()
    print(f"Built {build(output=args.output)}")
