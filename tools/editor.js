"use strict";
const $=id=>document.getElementById(id),el=(tag,cls,text)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(text!==undefined)x.textContent=text;return x;};
const groups=[
 ["identity","Ana sayfa ve kişisel bilgiler","Ana sayfa biyografisi, kurumsal bilgiler ve araştırma odağı. Biyografi otomatik PDF CV’de de kullanılır."],
 ["education","Hakkımda / Eğitim ve deneyim","Hakkımda giriş metni, akademik deneyim, eğitim, öğretim ve tez. Giriş metnini boş bırakırsanız sitede görünmez."],
 ["research","Araştırma","Araştırma alanları, projeler, yöntemler ve ilgi alanları."],
 ["publications","Yayınlar","İki dilde ortak yayın kayıtları. Başlık ve bibliyografik bilgileri özgün dilinde saklayın."],
 ["software","Yazılımlar","Geliştirme durumu ve iki dilde açıklamalar. Tüm projeler Yazılımlar sayfasında eşit kartlarla gösterilir."],
 ["notes","Haberler ve notlar","Okuma notları menüde bulunur; yeni notlar ana sayfada da görünür."],
 ["media","Fotoğraf ve CV","Fotoğraf yükleyin. Özel CV yüklenmezse akademik kayıtlarınızdan otomatik PDF oluşturulur."],
 ["settings","Site ve metrikler","Site adresi, renk tercihi ve tarihli Scholar verisi."]
];
const labels={site:"Site",name:"Ad / başlık",title:"Ünvan / başlık",email:"E-posta",links:"Akademik bağlantılar",baseUrl:"Site adresi (HTTPS)",accent:"Vurgu rengi",affiliation:"Kurum",location:"Konum",lead:"Kısa araştırma özeti",bio:"Ana sayfa biyografisi (otomatik CV’de de kullanılır)",aboutBio:"Hakkımda giriş metni (isteğe bağlı)",homeContactIntro:"Ana sayfa iletişim metni",contactIntro:"İletişim sayfası giriş metni",focus:"Güncel araştırma odağı (Ana sayfa ve Araştırma)",education:"Eğitim",workExperience:"Akademik deneyim",teaching:"Öğretim",thesis:"Tez",degree:"Derece",institution:"Kurum",year:"Yıl / dönem",description:"Açıklama",course:"Ders",role:"Görev",researchAreas:"Araştırma alanları",projects:"Projeler",researchInterests:"Araştırma ilgileri",methods:"Yöntemler",topics:"Alt başlıklar",id:"Benzersiz kimlik (harf/rakam/tire)",type:"Tür",period:"Tarih aralığı",status:"Durum",code:"Proje kodu",publications:"Yayınlar",articles:"Hakemli makaleler",conferences:"Konferans bildirileri",apa_citation:"Tam kaynakça",doi_link:"DOI adresi",researchArea:"Araştırma kategorisi",journal:"Dergi",venue:"Kongre adı, yer ve tarih",software:"Bilimsel yazılım",acronym:"Açılım",features:"Özellikler / kapsam",link:"Bağlantı",en:"English",tr:"Türkçe",news:"Haberler",literatureNotes:"Okuma notları",summary:"Özet",date:"Tarih",scholar:"Scholar kaydı",updatedAt:"Veri tarihi (ISO YYYY-MM-DD)",citations:"Kayıtlı atıf sayısı",hIndex:"h-index",i10Index:"i10-index",source:"Kaynak",scholarId:"Scholar kimliği",computational:"Hesaplamalı",experimental:"Deneysel",hardware:"Donanım",goatcounterCode:"GoatCounter site kodu (kullanıcı adı; boşsa ölçüm kapalı)",publicVisitCounter:"Canlı sitede toplam ziyaret rozetini göster",statusAsOf:"Durum kayıt tarihi (YYYY-MM-DD; güncellerken değiştirin)",notesIntro:"Okuma notları giriş metni",notesEmpty:"Henüz not yok metni",language:"Dil",subject:"Konu",degreeLabel:"Derece başlığı"};
const templates={education:{degree:"",institution:"",year:"",description:""},workExperience:{role:"",institution:"",year:"",description:""},teaching:{course:""},researchAreas:{id:"new-area",title:"",description:"",topics:[]},topics:{title:"",description:""},projects:{code:"",type:"",role:"",title:"",period:"",status:"",statusAsOf:""},articles:{title:"",researchArea:"",journal:"",citations:"",year:new Date().getFullYear(),apa_citation:"",doi_link:""},conferences:{year:new Date().getFullYear(),title:"",researchArea:"",venue:"",link:""},software:{name:"",status:"development",acronym:"",en:{description:"",features:[]},tr:{description:"",features:[]},link:""},news:{title:"",date:"",summary:"",link:""},literatureNotes:{title:"",date:"",summary:"",link:""}};
let state,token,assets,uploads={},current="identity",dirty=false;
const setDirty=()=>{dirty=true;$("status").textContent="Kaydedilmemiş değişiklikler var.";};
const title=(key)=>labels[key]||key;
function field(object,key){
 const value=object[key],box=el("div","field");
 if(Array.isArray(value)){
  const wrap=el("fieldset"),legend=el("legend","",title(key));wrap.append(legend);
  function draw(){
   wrap.querySelectorAll(".entry,.add").forEach(x=>x.remove());
   value.forEach((item,i)=>{
    const row=el("div","entry");
    if(typeof item==="string"){const ln=el("div","array-row"),inp=el("input");inp.value=item;inp.setAttribute("aria-label",title(key)+" "+(i+1));inp.addEventListener("input",()=>{value[i]=inp.value;setDirty()});ln.append(inp,remove());row.append(ln);}
    else{const det=el("details");det.append(el("summary","",item.title||item.name||item.degree||item.role||item.course||item.code||("Kayıt "+(i+1))));const fields=el("div");Object.keys(item).forEach(k=>fields.append(field(item,k)));const actions=el("div","item-actions");actions.append(move("↑",-1),move("↓",1),remove());det.append(fields,actions);row.append(det);}
    wrap.append(row);
    function remove(){const b=el("button","tiny danger","Sil");b.type="button";b.addEventListener("click",()=>{if(typeof item==="string"||confirm("Bu kaydı silmek istediğinize emin misiniz?")){value.splice(i,1);setDirty();draw()}});return b}
    function move(str,delta){const b=el("button","tiny",str);b.type="button";b.disabled=i+delta<0||i+delta>=value.length;b.setAttribute("aria-label",delta<0?"Yukarı taşı":"Aşağı taşı");b.addEventListener("click",()=>{[value[i],value[i+delta]]=[value[i+delta],value[i]];setDirty();draw()});return b}
   });
   const add=el("button","add","+ "+title(key)+" ekle");add.type="button";add.addEventListener("click",()=>{value.push(templates[key]?structuredClone(templates[key]):"");setDirty();draw();const last=wrap.querySelector(".entry:nth-last-child(2) details");if(last)last.open=true});wrap.append(add);
  }draw();return wrap;
 }
 if(value&&typeof value==="object"){
   const fs=el("fieldset");fs.append(el("legend","",title(key)));Object.keys(value).forEach(k=>fs.append(field(value,k)));return fs;
 }
 let inp;
 const label=el("label","",title(key));const id="f-"+Math.random().toString(36).slice(2);label.htmlFor=id;
 if(key==="publicVisitCounter"||key==="accent"||key==="status"&&["development","released","draft"].includes(value)){
   inp=el("select");const opts=key==="publicVisitCounter"?{"off":"Hayır — yalnız yönetim panelinde izle","on":"Evet — sitede de göster"}:key==="accent"?{"teal":"Turkuaz","blue":"Mavi","violet":"Mor"}:{"development":"Geliştirme aşamasında","released":"Yayımlandı","draft":"Fikir aşaması"};
   for(const [v,t] of Object.entries(opts)){const op=el("option","",t);op.value=v;inp.append(op)}inp.value=value;
 }else if(typeof value==="number"||key==="citations"){inp=el("input");inp.type="number";inp.min=0;inp.step=1;inp.value=value;}
 else if(["bio","aboutBio","homeContactIntro","contactIntro","description","focus","lead","apa_citation","venue","summary","title"].includes(key)||String(value).length>90){inp=el("textarea");inp.value=value??"";inp.rows=String(value).length>180?4:2;}
 else{inp=el("input");inp.value=value??"";if(key.includes("link")||["baseUrl","orcid","googleScholar","linkedin","github","researchgate"].includes(key))inp.type="url";}
 inp.id=id;inp.addEventListener("input",()=>{object[key]=key==="citations"&&inp.value===""?"":typeof value==="number"||key==="citations"?Number(inp.value):inp.value;setDirty()});box.append(label,inp);return box;
}
function showKeys(parent,obj,keys){keys.forEach(k=>{if(Object.hasOwn(obj,k))parent.append(field(obj,k))});}
function localFields(keys){const wrap=el("div","localized");for(const language of ["en","tr"]){const pane=el("div");pane.append(el("h2","",title(language)));showKeys(pane,state.locales[language],keys);wrap.append(pane)}return wrap}
function mediaField(key,accept,name){
 const card=el("div","upload-row");card.append(el("h2","",name),el("p","hint",uploads[key]===null?"Kaldırılacak":uploads[key]?"Yeni dosya seçildi":assets[key]||"Dosya yüklenmedi; varsayılan çıktı kullanılacak."));
 const input=el("input");input.type="file";input.accept=accept;input.setAttribute("aria-label",name);
 input.addEventListener("change",async()=>{const file=input.files[0];if(!file)return;if(file.size>(key==="profile"?8:10)*1024*1024){alert("Dosya çok büyük.");return}const reader=new FileReader();$("save").disabled=true;$("publish").disabled=true;$("form").inert=true;const done=()=>{$("save").disabled=false;$("publish").disabled=false;$("form").inert=false};reader.onload=()=>{uploads[key]={data:String(reader.result).split(",")[1]};setDirty();render();done()};reader.onerror=()=>{$("status").textContent="Dosya okunamadı. Tekrar seçin.";done()};reader.readAsDataURL(file)});
 const remove=el("button","tiny danger","Kaldır / otomatik çıktıya dön");remove.addEventListener("click",()=>{uploads[key]=null;setDirty();render()});card.append(input,remove);return card
}
function render(){
 const form=$("form");form.replaceChildren();const tab=groups.find(g=>g[0]===current);$("heading").replaceChildren(el("h1","",tab[1]),el("p","",tab[2]));
 for(const b of $("tabs").children)b.classList.toggle("active",b.dataset.id===current);
 switch(current){
 case "identity":showKeys(form,state.site,["name","email","links"]);form.append(localFields(["title","affiliation","location","lead","bio","focus","homeContactIntro","contactIntro"]));break;
 case "education":form.append(localFields(["aboutBio","education","workExperience","teaching","thesis"]));break;
 case "research":form.append(localFields(["researchAreas","projects","methods","researchInterests"]));break;
 case "publications":showKeys(form,state.publications,["articles","conferences"]);break;
 case "software":showKeys(form,state,["software"]);break;
 case "notes":form.append(localFields(["news","notesIntro","notesEmpty","literatureNotes"]));break;
 case "media":form.append(mediaField("profile","image/jpeg,image/png,image/webp","Profil fotoğrafı"),mediaField("cv-en","application/pdf","İngilizce CV (özel PDF)"),mediaField("cv-tr","application/pdf","Türkçe CV (özel PDF)"));break;
 case "settings":{
  showKeys(form,state.site,["baseUrl","accent"]);showKeys(form,state,["scholar"]);
  state.site.goatcounterCode??="";state.site.publicVisitCounter??="off";
  const block=el("fieldset");block.append(el("legend","","Ziyaret istatistikleri"));
  block.append(el("p","hint","GoatCounter ücretsiz hesabındaki site kodunu gir. Kaydet ve yayımla. Aynı oturumdaki sayfa yenileme ve gezinmeler tek ziyaret olarak ölçülür."));
  const link=(url,label)=>{const a=el("a","secondary",label);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a;};
  block.append(field(state.site,"goatcounterCode"),field(state.site,"publicVisitCounter"));
  const links=el("div","actions");
  links.append(link("https://www.goatcounter.com/signup","GoatCounter hesabı oluştur"));
  const code=state.site.goatcounterCode;
  if(/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/.test(code)){
    links.append(link("https://"+code+".goatcounter.com/","İstatistikleri aç ↗"));
    try{const site=new URL(state.site.baseUrl);if(site.protocol==="https:"){site.hash="toggle-goatcounter";links.append(link(site.href,"Kendi tarayıcımda sayımı aç/kapat ↗"));}}catch{}
  }
  block.append(links,el("p","hint","Kendi tarayıcını sayım dışında bırakmak için yukarıdaki bağlantıyı bir kez kullan. Her kullandığında tercih tersine döner. Her yeni tarayıcıda bu ayarı yapabilirsin. Site üzerindeki sayaç için GoatCounter ayarlarından ziyaret sayısının herkese açık gösterimine izin ver."));
  form.append(block);break;
 }
 }
}
async function setup(){
 try{const response=await fetch("/api/state");if(!response.ok)throw Error("Yerel sunucuya erişilemedi.");const payload=await response.json();state=payload.data;token=payload.token;assets=payload.assets;
 for(const [id,label] of groups){const b=el("button","",label);b.dataset.id=id;b.addEventListener("click",()=>{current=id;render()});$("tabs").append(b)}render();$("status").textContent="Hazır. Kaydettiğinizde yerel site yeniden oluşturulur.";$("save").disabled=false;$("publish").disabled=false;
 }catch(e){$("status").textContent=e.message;$("status").className="error"}
 $("save").addEventListener("click",async()=>{const b=$("save");b.disabled=true;$("publish").disabled=true;$("form").inert=true;$("status").textContent="Doğrulanıyor ve site oluşturuluyor…";$("status").className="";try{const r=await fetch("/api/save",{method:"POST",headers:{"Content-Type":"application/json","X-Editor-Token":token},body:JSON.stringify({data:state,uploads})});const result=await r.json();if(!r.ok)throw Error(result.error);dirty=false;uploads={};assets=result.assets;$("status").textContent="Kaydedildi. Önizlemeyi açıp kontrol edin; GitHub değişmedi.";render()}catch(e){$("status").className="error";$("status").textContent=e.message}finally{b.disabled=false;$("form").inert=false;$("publish").disabled=false}});
 $("publish").addEventListener("click",async()=>{
  const b=$("publish");b.disabled=true;$("save").disabled=true;$("form").inert=true;
  $("status").className="";$("status").textContent="Kaydediliyor ve GitHub’a gönderiliyor…";
  try{
   // Clicking Publish is the user's explicit publication action. Save any
   // currently edited values first; keep them on disk even if push fails.
   if(dirty){
    const saved=await fetch("/api/save",{method:"POST",headers:{"Content-Type":"application/json","X-Editor-Token":token},body:JSON.stringify({data:state,uploads})});
    const receipt=await saved.json();if(!saved.ok)throw Error(receipt.error);
    dirty=false;uploads={};assets=receipt.assets;render();
   }
   const r=await fetch("/api/publish",{method:"POST",headers:{"Content-Type":"application/json","X-Editor-Token":token},body:JSON.stringify({confirm:true})});
   const result=await r.json();if(!r.ok)throw Error(result.error);
   // Synchronize editor with any remotely updated Scholar values.
   const fresh=await fetch("/api/state");
   if(fresh.ok){const payload=await fresh.json();state=payload.data;token=payload.token;assets=payload.assets;render();}
   $("status").textContent=result.changed?"GitHub’a gönderildi ("+result.commit+"). GitHub Actions tamamlandığında canlı site güncellenir.":"Gönderilecek yeni içerik yok. GitHub kaydı güncel.";
  }catch(e){$("status").className="error";$("status").textContent=e.message}
  finally{b.disabled=false;$("save").disabled=false;$("form").inert=false}
 });
 window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue=""}});
}
setup();
