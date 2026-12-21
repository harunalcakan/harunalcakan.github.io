/* Local preview only. Edit source records, never generated HTML. */
(() => {
"use strict";
const lang=document.documentElement.lang==="tr"?"tr":"en";
const page=(location.pathname.split("/").pop()||"index.html").replace(/\.html$/,"");
const main=document.querySelector("main#main"); if(!main)return;
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
const norm=s=>String(s??"").replace(/\s+/g," ").trim();
const eq=(a,b)=>norm(a)!==""&&norm(a)===norm(b);
const labels={name:"Ad",title:"Başlık",bio:"Ana sayfa biyografisi",aboutBio:"Hakkımda metni",lead:"Kısa araştırma özeti",focus:"Araştırma odağı",affiliation:"Kurum",location:"Konum",degree:"Derece",role:"Görev",institution:"Kurum",year:"Yıl",description:"Açıklama",acronym:"Açılım",summary:"Özet",date:"Tarih",link:"Bağlantı",doi_link:"DOI",apa_citation:"Kaynakça",venue:"Konferans bilgisi",status:"Durum",features:"Özellikler",email:"E-posta",course:"Ders"};
const sectionNames={"index:research_focus":"Güncel araştırma odağı","index:notes":"Okuma notları","index:news":"Haberler","index:selected":"Seçili yayınlar","index:contact":"İletişim","about:work":"Akademik deneyim","about:education":"Eğitim","about:thesis":"Tez","about:teaching":"Öğretim","research:areas":"Araştırma alanları","research:projects":"Araştırma projeleri","research:methods":"Yöntemler ve araçlar","research:interests":"Araştırma ilgileri","contact:profile":"Akademik profiller"};
const buttonNames={"index:download":"Ana sayfa — CV indir","index:research":"Ana sayfa — Araştırmaları incele","index:notes":"Ana sayfa — Tüm okuma notları","index:allpub":"Ana sayfa — Tüm yayınlar","index:email":"Ana sayfa — E-posta","about:download":"Hakkımda — CV indir","about:cv":"Hakkımda — Akademik CV","publications:articles":"Yayınlar — Makaleler","publications:conferences":"Yayınlar — Konferanslar","publications:scholar":"Yayınlar — Google Scholar","contact:email":"İletişim — E-posta","cv:download":"Akademik CV — İndir","cv:print":"Akademik CV — Yazdır"};
let active=true,busy=false,lastTarget=null;
const host=el("div");host.id="local-visual-editor";document.body.append(host);
const shadow=host.attachShadow({mode:"open"});
const style=el("style");style.textContent=`
:host{all:initial;font:14px/1.5 system-ui,sans-serif;color:#e8eef4}
.bar{position:fixed;z-index:2147483000;bottom:14px;left:50%;transform:translateX(-50%);max-width:calc(100vw - 24px);display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:7px;padding:9px 12px;border:1px solid #506279;border-radius:9px;background:#1e293b;color:#e8eef4;box-shadow:0 5px 30px #0006}
button,a{box-sizing:border-box;font:inherit;cursor:pointer;padding:8px 12px;border:1px solid #60758b;border-radius:5px;background:#293a4d;color:#fff;text-decoration:none}button:disabled{opacity:.5;cursor:wait}.primary{background:#17645e;border-color:#42a99b}.danger{color:#ffc8c8;border-color:#c77777}.hint{font-size:12px;color:#c1cbd5}.panel{width:min(610px,calc(100vw - 32px));max-height:85vh;overflow:auto;box-sizing:border-box;border:1px solid #506279;border-radius:10px;background:#1e293b;color:#e8eef4;padding:20px;box-shadow:0 10px 50px #0008}dialog::backdrop{background:#0009}h2{margin:0 0 12px;font-size:19px;color:#fff}label{display:block;margin:12px 0 4px}textarea,input,select{box-sizing:border-box;font:inherit;color:#edf2fa;background:#111b29;border:1px solid #60758b;border-radius:5px;padding:9px;width:100%}textarea{min-height:75px;resize:vertical}input[type=checkbox]{width:auto;margin-right:8px}.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}p{margin:8px 0}.status{max-width:320px;overflow-wrap:anywhere}.status:empty{display:none}.hidden-row{display:flex;justify-content:space-between;align-items:center;gap:10px;margin:8px 0}
`;shadow.append(style);
const bar=el("div");bar.className="bar";shadow.append(bar);
const dialog=el("dialog");dialog.className="panel";shadow.append(dialog);
const status=el("span");status.className="hint status";status.setAttribute("role","status");
const button=(txt,fn,cls="")=>{const b=el("button",txt);b.type="button";b.className=cls;b.onclick=fn;return b;};
const link=el("a","Panel");link.href="/";link.target="_blank";link.rel="noopener";
const mode=button("Düzenleme: Açık",()=>{active=!active;mode.textContent="Düzenleme: "+(active?"Açık":"Kapalı");clearHighlight();});
const publishButton=button("Yayımla",publish,"primary");
bar.append(mode,button("Gizli öğeler",restoreMenu),link,publishButton,status);
status.textContent=sessionStorage.getItem("visual-editor-message")||"Bir metne veya bölüme tıkla / sağ tıkla.";sessionStorage.removeItem("visual-editor-message");
const tip=el("style");document.head.append(tip);
function clearHighlight(){if(lastTarget)lastTarget.style.outline="";lastTarget=null;}
function highlight(e){if(lastTarget===e)return;clearHighlight();lastTarget=e;e.style.outline="2px dashed #2dd4bf";}
async function state(){const r=await fetch("/api/state",{cache:"no-store"});if(!r.ok)throw Error("Yerel yönetim paneline erişilemedi.");return r.json();}
async function post(path,token,body){const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Editor-Token":token},body:JSON.stringify(body)});const j=await r.json();if(!r.ok)throw Error(j.error||"İşlem tamamlanamadı.");return j;}
function open(title){dialog.replaceChildren(el("h2",title));if(!dialog.open)dialog.showModal();}
function actions(...nodes){const a=el("div");a.className="actions";a.append(...nodes,button("Kapat",()=>dialog.close()));dialog.append(a);}
function problem(e){status.textContent=e.message;const p=el("p",e.message);p.style.color="#ffc8c8";dialog.append(p);}
async function change(snapshot,mutate){
 if(busy)return;busy=true;status.textContent="Kaydediliyor…";
 try{
  const fresh=await state();
  if(JSON.stringify(fresh.data)!==JSON.stringify(snapshot.data))throw Error("Başka bir panelde değişiklik olmuş. Sayfayı yenileyip yeniden dene.");
  mutate(fresh.data);
  await post("/api/save",fresh.token,{data:fresh.data,uploads:{}});
  sessionStorage.setItem("visual-editor-message","Kaydedildi. Yayımla ile canlı siteye gönder.");
  location.reload();
 }catch(e){problem(e);}finally{busy=false;}
}
async function publish(){
 if(busy)return;if(!confirm("Kaydedilmiş değişiklikler canlı siteye gönderilsin mi?"))return;
 busy=true;publishButton.disabled=true;status.textContent="GitHub'a gönderiliyor…";
 try{const s=await state(),r=await post("/api/publish",s.token,{confirm:true});status.textContent=r.changed?"GitHub'a gönderildi. Pages güncellemesini bekle.":"GitHub kaydı güncel.";}catch(e){status.textContent=e.message;}finally{busy=false;publishButton.disabled=false;}
}
const read=(d,p)=>p.reduce((v,k)=>v?.[k],d);
function set(d,p,v){const owner=read(d,p.slice(0,-1));owner[p.at(-1)]=v;}
const lp=["locales",lang];
const isShared=p=>p[0]!=="locales";
function addField(parent,key,value){
 const wrap=el("div"),label=el("label",labels[key]||key);let input;
 if(key==="status"&&["draft","development","released"].includes(value)){
  input=el("select");for(const [v,t] of Object.entries({draft:"Fikir aşaması",development:"Geliştirme aşamasında",released:"Yayımlandı"})){const opt=el("option",t);opt.value=v;input.append(opt);}input.value=value;
 }else{input=el("textarea");input.rows=String(value).length>110?4:2;input.value=Array.isArray(value)?value.join("\n"):String(value??"");}
 label.append(input);wrap.append(label);parent.append(wrap);
 return ()=>Array.isArray(value)?input.value.split("\n").map(x=>x.trim()).filter(Boolean):typeof value==="number"?Number(input.value):input.value;
}
function recordTarget(d,e){
 const card=e.closest("article,.area-card,.topics>div");
 if(!card)return null;
 const title=card.querySelector("h2,h3,h4");if(!title)return null;
 const text=title.textContent;
 const candidates=[];
 const scan=(path,key)=>{const arr=read(d,path);if(!Array.isArray(arr))return;arr.forEach((x,i)=>{if(x&&typeof x==="object"&&eq(x[key],text))candidates.push([...path,i]);});};
 if(page==="software")scan(["software"],"name");
 if(page==="publications"||page==="index"){scan(["publications","articles"],"title");scan(["publications","conferences"],"title");}
 if(page==="about"){scan([...lp,"education"],"degree");scan([...lp,"workExperience"],"role");}
 if(["research","index"].includes(page)){scan([...lp,"researchAreas"],"title");scan([...lp,"projects"],"title");}
 if(["notes","index"].includes(page)){scan([...lp,"news"],"title");scan([...lp,"literatureNotes"],"title");}
 return candidates.length===1?candidates[0]:null;
}
function textTarget(d,e){
 if(page==="index"){
  const map=[[".hero h1",["site","name"]],[".hero .eyebrow",[...lp,"title"]],[".hero-lead",[...lp,"lead"]],[".hero .bio",[...lp,"bio"]],[".profile-card .affiliation",[...lp,"affiliation"]],[".profile-card .muted",[...lp,"location"]],[".focus",[...lp,"focus"]]];
  for(const [selector,path] of map)if(e.matches(selector)&&eq(read(d,path),e.textContent))return path;
 }
 if(page==="about"&&e.matches(".about-bio"))return [...lp,"aboutBio"];
 if(page==="research"&&e.matches(".page-head .lead"))return [...lp,"focus"];
 if(page==="notes"&&e.matches(".page-head .lead")&&eq(read(d,[...lp,"notesIntro"]),e.textContent))return [...lp,"notesIntro"];
 return null;
}
function buttonForm(snap,e,key){
 const oldLabel=norm(e.textContent),oldUrl=e.getAttribute("href");
 open("Butonu düzenle");
 dialog.append(el("p",buttonNames[key]||key));
 const label=addField(dialog,"Buton metni",oldLabel);
 const url=oldUrl!==null?addField(dialog,"Bağlantı adresi",oldUrl):null;
 if(url)dialog.append(el("p","Boş bırakırsan varsayılan bağlantı geri gelir. Web adresi (https://...), mevcut site sayfası veya mailto adresi kullanabilirsin."));
 dialog.append(el("p","Metin ve adres yalnızca bu sayfanın açık olan dilindeki butonu değiştirir. CV dosyası ve diğer sayfalardaki butonlar korunur."));
 const row=el("label"),both=el("input");both.type="checkbox";both.checked=true;row.append(both,document.createTextNode("Gizlemeyi her iki dilde uygula"));dialog.append(row);
 actions(button("Kaydet",()=>change(snap,data=>{
  const r=data.locales[lang].buttonOverrides[key]??={};
  const text=label().trim();if(!text)delete r.label;else if(text!==oldLabel)r.label=text;
  if(url){const value=url().trim();if(!value)delete r.url;else if(value!==oldUrl)r.url=value;}
 }),"primary"),button("Butonu gizle",()=>change(snap,data=>{
  for(const language of both.checked?["en","tr"]:[lang]){const r=data.locales[language].buttonOverrides[key]??={};r.hidden=true;}
 }),"danger"),button("Varsayılana dön",()=>change(snap,data=>{delete data.locales[lang].buttonOverrides[key];})));
}
async function edit(e){
 clearHighlight();try{
 const snap=await state(),d=snap.data,sec=e.closest("[data-visual-section]")?.dataset.visualSection;
 const clicked=e.closest("[data-visual-button]");
 if(clicked&&Object.hasOwn(buttonNames,clicked.dataset.visualButton)){buttonForm(snap,clicked,clicked.dataset.visualButton);return;}
 const field=textTarget(d,e),rec=field?null:recordTarget(d,e);
 open("Sayfada düzenle");
 const buttons=[];
 if(sec==="research:methods"){
  const defaults={en:{heading:"Methods & tools",computational:"Computational",experimental:"Experimental",software:"Software",hardware:"Hardware & laboratory infrastructure"},tr:{heading:"Yöntemler ve araçlar",computational:"Hesaplamalı",experimental:"Deneysel",software:"Yazılımlar",hardware:"Donanım ve laboratuvar altyapısı"}};
  const edits=[];
  dialog.append(el("p","Başlıkları ve etiketleri iki dilde ayrı düzenle. Her satıra bir yöntem veya araç yaz; kaldırmak için satırı sil. Boş kategori gösterilmez. Yöntem listeleri akademik CV’de de kullanılabilir."));
  for(const language of [lang,lang==="en"?"tr":"en"]){
   const loc=d.locales[language], names=loc.methodLabels||{};
   dialog.append(el("h2",language==="en"?"English":"Türkçe"));
   edits.push([language,"heading",addField(dialog,"Bölüm başlığı",names.heading||defaults[language].heading),null]);
   for(const k of ["computational","experimental","software","hardware"]){
    edits.push([language,k,addField(dialog,defaults[language][k]+" — başlık",names[k]||defaults[language][k]),addField(dialog,"Etiketler (her satıra bir tane)",loc.methods[k]||[])]);
   }
  }
  buttons.push(button("Kaydet",()=>change(snap,data=>{for(const [language,k,getTitle,getItems] of edits){const loc=data.locales[language];(loc.methodLabels??={})[k]=getTitle().trim();if(getItems)loc.methods[k]=getItems();}}),"primary"));
 }else if(sec==="index:contact"||(page==="contact"&&sec!=="contact:profile")){
  const home=sec==="index:contact",key=home?"homeContactIntro":"contactIntro";
  const heading=home?"Ana sayfa iletişim metni":"İletişim sayfası giriş metni";
  const translations=[
    ["en",addField(dialog,heading+" — English",d.locales.en[key]??"")],
    ["tr",addField(dialog,heading+" — Türkçe",d.locales.tr[key]??"")]
  ];
  const email=addField(dialog,"email",d.site.email);
  const extra=[];
  if(!home){
    extra.push([["site","name"],addField(dialog,"name",d.site.name)]);
    for(const language of ["en","tr"]){
      for(const k of ["title","affiliation","location"]){
        extra.push([["locales",language,k],addField(dialog,(labels[k]||k)+" — "+(language==="en"?"English":"Türkçe"),d.locales[language][k])]);
      }
    }
  }
  dialog.append(el("p","İletişim metinleri bu sayfaya özeldir. Boş bırakılırsa ilgili paragraf kaldırılır. E-posta ve kişisel bilgiler site genelinde ortaktır."));
  buttons.push(button("Kaydet",()=>change(snap,data=>{
    for(const [language,get] of translations)data.locales[language][key]=get();
    data.site.email=email().trim();
    for(const [path,get] of extra)set(data,path,get());
  }),"primary"));
 }else if(sec==="contact:profile"){
  const entries=Object.entries(d.site.links).map(([k,v])=>[k,addField(dialog,k,v)]);
  dialog.append(el("p","Bu bağlantılar ana sayfada da kullanılır. Boş bırakırsan bağlantı gösterilmez."));
  buttons.push(button("Kaydet",()=>change(snap,data=>{
    for(const [k,get] of entries){
      const value=get().trim();
      if(value&&!/^https?:\/\//i.test(value))throw Error("Bağlantılar http:// veya https:// ile başlamalı.");
      data.site.links[k]=value;
    }
  }),"primary"));
 }else if(field){
  const key=field.at(-1),value=read(d,field),get=addField(dialog,key,value);
  if(isShared(field)||["bio","focus","title","lead","affiliation","location"].includes(key))dialog.append(el("p","Bu alan başka sayfalarda veya otomatik CV’de de kullanılabilir."));
  buttons.push(button("Kaydet",()=>change(snap,data=>set(data,field,get())),"primary"));
  if(key==="aboutBio")buttons.push(button("Metni kaldır",()=>change(snap,data=>set(data,field,"")),"danger"));
 }else if(rec){
  const obj=read(d,rec),edits=[];
  const fields=page==="software"?["name","status","acronym","link"]:["title","degree","role","institution","year","description","summary","date","apa_citation","venue","doi_link","link","status"];
  for(const key of fields)if(Object.hasOwn(obj,key))edits.push([ [...rec,key],addField(dialog,key,obj[key]) ]);
  if(page==="software"&&obj[lang])for(const key of ["description","features"])if(Object.hasOwn(obj[lang],key))edits.push([[...rec,lang,key],addField(dialog,key,obj[lang][key])]);
  if(isShared(rec))dialog.append(el("p","Ortak kayıt: ad, durum veya yayın bilgileri iki dilde de değişebilir."));
  if(rec.includes("researchAreas"))dialog.append(el("p","Araştırma alanı ana sayfa ve Araştırma sayfasında kullanılır."));
  buttons.push(button("Kaydet",()=>change(snap,data=>{for(const [path,get] of edits)set(data,path,get());}),"primary"));
  if(!rec.includes("researchAreas"))buttons.push(button("Kaydı sil",()=>{if(confirm("Bu kaydı "+(isShared(rec)?"iki dilde de ":"")+"kalıcı olarak kaldırmak istiyor musun?"))change(snap,data=>read(data,rec.slice(0,-1)).splice(rec.at(-1),1));},"danger"));
 }
 if(sec&&Object.hasOwn(sectionNames,sec)){
  const row=el("label");const both=el("input");both.type="checkbox";both.checked=true;row.append(both,document.createTextNode("Her iki dilde uygula"));dialog.append(row);
  buttons.push(button("Bölümü gizle",()=>change(snap,data=>{for(const l of both.checked?["tr","en"]:[lang]){const list=data.locales[l].hiddenSections??=[];if(!list.includes(sec))list.push(sec);}}),"danger"));
 }
 if(!buttons.length)dialog.append(el("p","Bu öğe doğrudan düzenlenemiyor. İlgili kartın başlığına tıkla veya yönetim panelini kullan."));
 actions(...buttons);
 }catch(err){status.textContent=err.message;}
}
async function restoreMenu(){
 try{const snap=await state();open("Gizli bölümler ve butonlar");const keys=new Set([...snap.data.locales.en.hiddenSections,...snap.data.locales.tr.hiddenSections]);
 const hiddenButtons=new Set();
 for(const language of ["en","tr"])for(const [key,r] of Object.entries(snap.data.locales[language].buttonOverrides||{}))if(r.hidden)hiddenButtons.add(key);
 if(!keys.size&&!hiddenButtons.size)dialog.append(el("p","Gizlenmiş öğe yok."));
 for(const key of hiddenButtons){
  const row=el("div");row.className="hidden-row";
  const languages=["en","tr"].filter(l=>snap.data.locales[l].buttonOverrides[key]?.hidden).map(l=>l.toUpperCase()).join(", ");
  row.append(el("span",(buttonNames[key]||key)+" ("+languages+")"),button("Geri göster",()=>change(snap,data=>{
   for(const language of ["en","tr"]){const r=data.locales[language].buttonOverrides[key];if(r)delete r.hidden;}
  })));dialog.append(row);
 }
 for(const key of keys){const row=el("div");row.className="hidden-row";row.append(el("span",sectionNames[key]||key),button("Geri göster",()=>change(snap,data=>{for(const l of ["en","tr"])data.locales[l].hiddenSections=data.locales[l].hiddenSections.filter(x=>x!==key);})));dialog.append(row);}
 if(page==="about"&&!snap.data.locales[lang].aboutBio){const get=addField(dialog,"aboutBio","");dialog.append(button("Hakkımda metni ekle",()=>change(snap,d=>{d.locales[lang].aboutBio=get();}),"primary"));}
 actions();}catch(e){status.textContent=e.message;}
}
function target(e){return e.target.closest("[data-visual-button],h1,h2,h3,h4,p,li,.date,article,.contact-card,.contact-banner,.profile-links,[data-visual-section]");}
function activate(e){if(!active||dialog.open||!main.contains(e.target))return;const t=target(e);if(!t)return;if(e.type==="click"&&!e.target.closest("[data-visual-button]")&&e.target.closest("button,a:not(.area-card):not(article a)")&&!e.target.closest(".contact-banner,.contact-card,[data-visual-section='contact:profile']"))return;e.preventDefault();e.stopPropagation();edit(t);}
main.addEventListener("click",activate,true);main.addEventListener("contextmenu",activate,true);
main.addEventListener("mouseover",e=>{if(active){const t=target(e);if(t)highlight(t);}});
main.addEventListener("mouseleave",clearHighlight);
dialog.addEventListener("close",clearHighlight);
})();
