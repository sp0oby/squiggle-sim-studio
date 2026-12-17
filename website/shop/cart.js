(()=>{
const CAT={"shocked-tee-s": {"name": "the shocked tee (S)", "price_cents": 2800, "img": "/img/merch/tee.webp", "slug": "shocked-tee", "size": "S"}, "shocked-tee-m": {"name": "the shocked tee (M)", "price_cents": 2800, "img": "/img/merch/tee.webp", "slug": "shocked-tee", "size": "M"}, "shocked-tee-l": {"name": "the shocked tee (L)", "price_cents": 2800, "img": "/img/merch/tee.webp", "slug": "shocked-tee", "size": "L"}, "shocked-tee-xl": {"name": "the shocked tee (XL)", "price_cents": 2800, "img": "/img/merch/tee.webp", "slug": "shocked-tee", "size": "XL"}, "shocked-tee-2xl": {"name": "the shocked tee (2XL)", "price_cents": 3000, "img": "/img/merch/tee.webp", "slug": "shocked-tee", "size": "2XL"}, "what-if-hoodie-s": {"name": "the what if? hoodie (S)", "price_cents": 5200, "img": "/img/merch/hoodie.webp", "slug": "what-if-hoodie", "size": "S"}, "what-if-hoodie-m": {"name": "the what if? hoodie (M)", "price_cents": 5200, "img": "/img/merch/hoodie.webp", "slug": "what-if-hoodie", "size": "M"}, "what-if-hoodie-l": {"name": "the what if? hoodie (L)", "price_cents": 5200, "img": "/img/merch/hoodie.webp", "slug": "what-if-hoodie", "size": "L"}, "what-if-hoodie-xl": {"name": "the what if? hoodie (XL)", "price_cents": 5200, "img": "/img/merch/hoodie.webp", "slug": "what-if-hoodie", "size": "XL"}, "what-if-hoodie-2xl": {"name": "the what if? hoodie (2XL)", "price_cents": 5500, "img": "/img/merch/hoodie.webp", "slug": "what-if-hoodie", "size": "2XL"}, "kevin-mug": {"name": "the kevin mug", "price_cents": 1700, "img": "/img/merch/mug.webp", "slug": "kevin-mug", "size": null}, "sticker-sheet": {"name": "sticker sheet", "price_cents": 900, "img": "/img/merch/stickers.webp", "slug": "sticker-sheet", "size": null}}, FREE=7500, KEY="ss-cart";
const $=s=>document.querySelector(s);
const money=c=>"$"+(c/100).toFixed(2).replace(".00","");
let cart=[];
try{cart=JSON.parse(localStorage.getItem(KEY)||"[]").filter(l=>CAT[l.sku]&&l.qty>0)}catch(e){cart=[]}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(cart))}catch(e){}};
const drawer=$("#cart"),lines=$("#lines");
let lastFocus=null;
function render(){
  const n=cart.reduce((a,l)=>a+l.qty,0);
  document.querySelectorAll("[data-count]").forEach(b=>b.textContent=n);
  if(!cart.length){lines.innerHTML='<li class="empty" style="display:block;border:0">Your cart is empty. Kevin is shocked, but not surprised.</li>';}
  else lines.innerHTML=cart.map((l,i)=>{const c=CAT[l.sku];return `<li><img src="${c.img}" alt=""><div><h3>${c.name.replace(/ \(.*/,"")}</h3><p>${c.size?("size "+c.size+" · "):""}${money(c.price_cents)}</p>
  <div style="display:flex;align-items:center"><div class="qty"><button type="button" data-i="${i}" data-d="-1" aria-label="One fewer">-</button><output>${l.qty}</output><button type="button" data-i="${i}" data-d="1" aria-label="One more">+</button></div><button class="rm" type="button" data-rm="${i}">remove</button></div></div><b style="font:400 24px/1 Brush,cursive">${money(c.price_cents*l.qty)}</b></li>`}).join("");
  const sub=cart.reduce((a,l)=>a+CAT[l.sku].price_cents*l.qty,0);
  $("#subtotal").textContent=money(sub);
  $("#shipnote").textContent=FREE&&sub>=FREE?"Free US shipping on this order. Any tax is added at checkout.":(FREE?`Add ${money(FREE-sub)} more for free US shipping. Shipping and any tax are added at checkout.`:"Shipping and any tax are added at checkout.");
  $("#checkout").disabled=!cart.length;
}
function open(){lastFocus=document.activeElement;drawer.classList.add("open");drawer.setAttribute("aria-hidden","false");$("#cartnote").hidden=true;setTimeout(()=>drawer.querySelector(".x").focus(),50)}
function close(){drawer.classList.remove("open");drawer.setAttribute("aria-hidden","true");lastFocus&&lastFocus.focus()}
document.addEventListener("click",e=>{
  const t=e.target.closest("button,[data-close-cart]");if(!t)return;
  if(t.matches("[data-open-cart]"))open();
  if(t.matches("[data-close-cart]"))close();
  if(t.dataset.d){const l=cart[+t.dataset.i];l.qty=Math.max(0,Math.min(10,l.qty+ +t.dataset.d));cart=cart.filter(x=>x.qty>0);save();render()}
  if(t.dataset.rm){cart.splice(+t.dataset.rm,1);save();render()}
});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&drawer.classList.contains("open"))close()});
function toast(msg){const t=$("#toast");t.textContent=msg;t.classList.add("on");clearTimeout(toast.h);toast.h=setTimeout(()=>t.classList.remove("on"),2200)}
const form=$("#buy");
if(form){
  let q=1;const qo=$("#q");
  form.querySelectorAll("[data-q]").forEach(b=>b.addEventListener("click",()=>{q=Math.max(1,Math.min(10,q+ +b.dataset.q));qo.textContent=q}));
  form.querySelectorAll('input[name=size]').forEach(r=>r.addEventListener("change",()=>{$("#price").textContent=money(+r.dataset.price)}));
  form.addEventListener("submit",e=>{e.preventDefault();
    const r=form.querySelector("input[name=size]:checked");const sku=r?r.value:form.dataset.sku;
    const l=cart.find(x=>x.sku===sku);if(l)l.qty=Math.min(10,l.qty+q);else cart.push({sku,qty:q});
    save();render();toast("added to cart!");open()});
  document.querySelectorAll(".thumbs button").forEach(b=>b.addEventListener("click",()=>{
    $("#mainimg").src=b.dataset.img;document.querySelectorAll(".thumbs button").forEach(x=>x.setAttribute("aria-pressed",x===b))}));
  const cb=document.querySelector("[data-chart]");if(cb)cb.addEventListener("click",()=>$("#chart").showModal());
}
$("#checkout").addEventListener("click",async()=>{
  const btn=$("#checkout"),note=$("#cartnote");btn.disabled=true;btn.textContent="one sec...";note.hidden=true;
  try{
    const r=await fetch("/api/checkout",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({items:cart})});
    const j=await r.json().catch(()=>({}));
    if(r.ok&&j.url){location.href=j.url;return}
    note.textContent=j.message||"Checkout didn't start. Please try again in a minute.";note.hidden=false;
  }catch(e){note.textContent="Couldn't reach checkout. Check your connection and try again.";note.hidden=false}
  btn.textContent="check out";btn.disabled=!cart.length;
});
render();
})();
