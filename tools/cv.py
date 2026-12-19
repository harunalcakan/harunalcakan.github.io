"""Generate an ATS-readable academic CV from maintained verified site records."""
from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether, HRFlowable, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1]
for name,filename in (("CVSans","DejaVuSans.ttf"),("CVSansBold","DejaVuSans-Bold.ttf")):
    if name not in pdfmetrics.getRegisteredFontNames(): pdfmetrics.registerFont(TTFont(name,str(ROOT/"assets"/filename)))
pdfmetrics.registerFontFamily("CVSans",normal="CVSans",bold="CVSansBold",italic="CVSans",boldItalic="CVSansBold")
def generate_cv(d,lang,dest):
    from build import LABEL
    t=LABEL[lang]; l=d["locales"][lang]; s=d["site"]; p=d["publications"]
    accent=colors.HexColor("#155c58"); ink=colors.HexColor("#202a29"); muted=colors.HexColor("#4e605d")
    styles={
        "name":ParagraphStyle("name",fontName="CVSansBold",fontSize=22,leading=26,textColor=ink,spaceAfter=5),
        "role":ParagraphStyle("role",fontName="CVSansBold",fontSize=10.3,leading=14,textColor=accent,spaceAfter=5),
        "intro":ParagraphStyle("intro",fontName="CVSans",fontSize=9.4,leading=13.4,textColor=ink,spaceAfter=6),
        "heading":ParagraphStyle("heading",fontName="CVSansBold",fontSize=12,leading=16,spaceBefore=11,spaceAfter=5,textColor=accent,keepWithNext=True),
        "item":ParagraphStyle("item",fontName="CVSans",fontSize=9.2,leading=12.4,spaceAfter=5,textColor=ink),
        "conference":ParagraphStyle("conference",fontName="CVSans",fontSize=9.0,leading=11.8,spaceAfter=4,textColor=ink),
        "detail":ParagraphStyle("detail",fontName="CVSans",fontSize=8.8,leading=12,textColor=muted,spaceAfter=4),
    }
    def e(v):return escape(str(v or "")).replace("\n","<br/>")
    def para(value,key="item"):return Paragraph(value,styles[key])
    story=[para(e(s["name"]),"name"),para(e(l["title"]),"role"),para(e(l["affiliation"])+" · "+e(l["location"]),"intro"),para(e(s["email"])+" · "+e(s["baseUrl"]),"detail"),para("ORCID: "+e(s["links"].get("orcid","").split("/")[-1]),"detail"),HRFlowable(width="100%",thickness=.7,color=accent,spaceBefore=4,spaceAfter=8),para(e(l["bio"]),"intro")]
    def head(label):story.append(para(e(label),"heading"))
    def item(v):story.append(KeepTogether([para(v)]))
    def chronology(items,key):
        for x in items:
            item(f'<b>{e(x[key])}</b> · {e(x["year"])}<br/>{e(x.get("institution"))}'+(f' — {e(x.get("description"))}' if x.get("description") else ""))
    head(t["education"]);chronology(l["education"],"degree")
    head(t["work"]);chronology(l["workExperience"],"role")
    head(t["teaching"]);item(" · ".join(e(x["course"]) for x in l["teaching"]))
    head(t["thesis"]);item(f'{e(l["thesis"]["title"])} ({e(l["thesis"]["year"])})')
    head(t["methods"])
    for key,label in [("computational","comp"),("experimental","exp"),("software","tools")]:
        item(f'<b>{e(t[label])}:</b> '+ "; ".join(e(x) for x in l["methods"][key]))
    head(t["projects"])
    for x in l["projects"]:
        item(f'<b>{e(x["code"])}</b> · {e(x["role"])} · {e(x["period"])}<br/>{e(x["title"])}')
    story.append(PageBreak())
    head(t["areas"])
    for x in l["researchAreas"]: item(f'<b>{e(x["title"])}</b><br/>{e(x["description"])}')
    head(t["software"])
    for x in d["software"]:
        if x["status"]=="draft":continue
        status=t[{"development":"dev","released":"released"}[x["status"]]]
        item(f'<b>{e(x["name"])}</b> — {e(status)}<br/>{e(x[lang]["description"])}')
    head(t["articles"])
    for x in sorted(p["articles"],key=lambda x:int(x["year"]),reverse=True):
        item(e(x.get("apa_citation") or x["title"])+(f'<br/><font color="#155c58">{e(x["doi_link"])}</font>' if x.get("doi_link") else ""))
    story.append(PageBreak())
    head(t["conferences"])
    for x in sorted(p["conferences"],key=lambda x:int(x["year"]),reverse=True):
        story.append(KeepTogether([para(f'<b>{e(x["title"])}</b><br/>{e(x["venue"])}',"conference")]))
    def page(canvas,doc):
        w,h=A4; canvas.setStrokeColor(colors.HexColor("#d0dfda"));canvas.line(17*mm,15*mm,w-17*mm,15*mm);canvas.setFont("CVSans",8);canvas.setFillColor(muted);canvas.drawString(17*mm,10*mm,s["name"]+" · "+t["cv"]);canvas.drawRightString(w-17*mm,10*mm,str(doc.page))
    doc=SimpleDocTemplate(str(dest),pagesize=A4,rightMargin=17*mm,leftMargin=17*mm,topMargin=16*mm,bottomMargin=20*mm,title=s["name"]+" — "+t["cv"],author=s["name"])
    doc.build(story,onFirstPage=page,onLaterPages=page)
