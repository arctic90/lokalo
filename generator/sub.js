(()=>{
const n=document.getElementById('nav');const sc=()=>n&&n.classList.toggle('sc',scrollY>30);addEventListener('scroll',sc,{passive:true});sc();
const b=document.getElementById('burger'),m=document.getElementById('mmenu');
if(b&&m){
  const close=()=>{m.classList.remove('open');b.setAttribute('aria-expanded','false')};
  b.addEventListener('click',()=>{const o=m.classList.toggle('open');b.setAttribute('aria-expanded',String(o))});
  m.addEventListener('click',e=>{if(e.target.closest('a'))close()});
  addEventListener('keydown',e=>{if(e.key==='Escape')close()});
}
})();
