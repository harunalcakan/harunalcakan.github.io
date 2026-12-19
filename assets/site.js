(() => {
 const root=document.documentElement, theme=document.getElementById('theme-toggle'), icon=document.getElementById('theme-icon');
 const dark=()=>root.dataset.theme==='dark'||(!root.dataset.theme&&matchMedia('(prefers-color-scheme: dark)').matches);
 const sync=()=>{if(icon)icon.textContent=dark()?'☀':'◐';if(theme)theme.setAttribute('aria-pressed',String(dark()));};
 sync();theme?.addEventListener('click',()=>{root.dataset.theme=dark()?'light':'dark';try{localStorage.setItem('portfolio-theme',root.dataset.theme)}catch{}sync()});
 const nav=document.getElementById('navigation'), menu=document.getElementById('menu-toggle');
 const close=()=>{nav?.classList.remove('open');menu?.setAttribute('aria-expanded','false')};
 menu?.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){close();menu?.focus()}});
 nav?.addEventListener('click',e=>{if(e.target.closest('a'))close()});
 document.getElementById('print-cv')?.addEventListener('click',()=>window.print());
 // Terminal-style name: maintain a stable width and a static accessible label.
 const brand=document.querySelector('.brand');
 if(brand){
   const raw=Array.from(brand.childNodes).filter(n=>!(n.nodeType===1&&n.classList.contains('cursor'))).map(n=>n.textContent).join('').trim();
   if(raw){
     const letters=Array.from(raw), firstLength=letters.indexOf(' ')<0?letters.length:letters.indexOf(' ');
     const make=(name,cls,text='')=>{const node=document.createElement(name);node.className=cls;node.textContent=text;return node;};
     const prompt=make('span','brand-prompt','>');
     const run=make('span','brand-run'), ghost=make('span','brand-static',raw+'_'), live=make('span','brand-live');
     const first=make('span','brand-first'), last=make('span','brand-last'), cursor=make('span','cursor','_');
     live.append(first,last,cursor);run.append(ghost,live);brand.replaceChildren(prompt,run);
     brand.setAttribute('aria-label',raw);prompt.setAttribute('aria-hidden','true');run.setAttribute('aria-hidden','true');
     const media=window.matchMedia('(prefers-reduced-motion: reduce)');
     let timer=0,index=letters.length,erasing=false,hovered=false,focused=false;
     const paint=n=>{first.textContent=letters.slice(0,Math.min(n,firstLength)).join('');last.textContent=letters.slice(firstLength,n).join('');};
     const paused=()=>media.matches||hovered||focused||document.hidden;
     const schedule=(delay)=>{clearTimeout(timer);if(!paused())timer=setTimeout(step,delay);};
     function step(){
       if(paused())return;
       if(erasing){index=Math.max(0,index-1);paint(index);if(index===0){erasing=false;schedule(450);}else schedule(52);}
       else{index=Math.min(letters.length,index+1);paint(index);if(index===letters.length){erasing=true;schedule(2250);}else schedule(95);}
     }
     function resume(){clearTimeout(timer);index=letters.length;erasing=true;paint(index);if(!paused())schedule(2250);}
     brand.addEventListener('pointerenter',()=>{hovered=true;resume();});
     brand.addEventListener('pointerleave',()=>{hovered=false;resume();});
     brand.addEventListener('focus',()=>{focused=true;resume();});
     brand.addEventListener('blur',()=>{focused=false;resume();});
     media.addEventListener('change',resume);
     document.addEventListener('visibilitychange',resume);
     resume();
   }
 }
 document.documentElement.classList.add('js');
})();
