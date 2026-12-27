import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Compass, Sparkles, ReceiptText, SlidersHorizontal, ShoppingBag, MapPin, ChevronDown, Star, Clock, Search, Plus, Minus, X, ArrowRight, Send, Leaf, Flame, Utensils, Check, Settings, PanelLeft, Soup} from 'lucide-react';
import './style.css';
import './history.css';

async function api(path, method='GET', body) {
  const r=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json'},body:body===undefined?undefined:JSON.stringify(body)});
  const data=await r.json(); if(!r.ok) throw Error(typeof data.detail==='string'?data.detail:'Please check your input'); return data;
}
const empty={items:[],subtotal:0,delivery_charge:0,total:0};
const cuisines=['All','South Indian','North Indian','Chinese','Biryani','Street Food'];
const colors=['#f6c684','#f4ae91','#ddc99c','#b9d3aa','#e9ac75','#e9c4a4'];
function random(n){const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)}
function Bowl({variant=0,hero=false}){
  const id=React.useId().replace(/:/g,'');
  const palette=variant%3===0?['#e7a13c','#f3c768','#b66c29']:variant%3===1?['#c86c32','#e9a44c','#994d23']:['#e7b768','#f3d58f','#a77335'];
  return <svg viewBox="0 0 300 220" className={hero?'hero-bowl':'food-bowl'} aria-hidden="true">
    <defs><radialGradient id={'plate'+id}><stop offset="0" stopColor="#fef4d9"/><stop offset=".72" stopColor="#f0d8ad"/><stop offset=".88" stopColor="#fff5dd"/><stop offset="1" stopColor="#c8ad84"/></radialGradient><filter id={'shadow'+id} x="-30%" y="-30%" width="160%" height="170%"><feGaussianBlur stdDeviation="5"/></filter><radialGradient id={'food'+id}><stop stopColor={palette[1]}/><stop offset="1" stopColor={palette[2]}/></radialGradient></defs>
    <ellipse cx="151" cy="124" rx="104" ry="86" fill="#422313" opacity=".25" filter={'url(#shadow'+id+')'}/>
    <ellipse cx="150" cy="107" rx="103" ry="88" fill={'url(#plate'+id+')'}/><ellipse cx="150" cy="107" rx="85" ry="71" fill="#aa794c" opacity=".45"/>
    <ellipse cx="150" cy="106" rx="80" ry="67" fill={'url(#food'+id+')'}/>
    {Array.from({length:210},(_,i)=>{let a=random(i+variant*33)*Math.PI*2,r=Math.sqrt(random(i+800));let x=150+75*r*Math.cos(a),y=106+61*r*Math.sin(a);return <ellipse key={i} cx={x} cy={y} rx={2+random(i+42)*4} ry={1+random(i+17)*1.6} transform={`rotate(${random(i+3)*180} ${x} ${y})`} fill={[...palette,'#f7d991','#bd792e'][i%5]} opacity=".92"/>})}
    {Array.from({length:15},(_,i)=>{let a=random(i+200)*6.28,r=Math.sqrt(random(i+320));let x=150+65*r*Math.cos(a),y=106+53*r*Math.sin(a);return <g key={i} transform={`translate(${x} ${y}) rotate(${i*39})`}><ellipse rx="6" ry="2.7" fill={i%2?'#49733a':'#719447'}/><path d="M-5 0L5 0" stroke="#a5b766" strokeWidth=".8"/></g>})}
    {Array.from({length:7},(_,i)=>{let a=i*2.4,r=18+random(i+6)*35,x=150+r*Math.cos(a),y=106+r*.8*Math.sin(a);return <rect key={i} x={x} y={y} width="12" height="9" rx="3" fill={i%2?'#eec17d':'#b65827'} stroke="#a3652b" strokeWidth="1" transform={`rotate(${i*33} ${x} ${y})`}/>})}
    <g transform="translate(202 60) rotate(30)"><path d="M-12 0Q0 -17 12 0L0 8Z" fill="#e7bf4d" stroke="#f7e5a0" strokeWidth="2"/><path d="M0 7L-7 -4M0 7L1 -8M0 7L8 -4" stroke="#fff0b0"/></g>
  </svg>
}
function MessageText({value}){
  const text=typeof value==='string'?value:'';
  const inline=line=>line.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part,i)=>{
    if(part.startsWith('**')&&part.endsWith('**'))return <strong key={i}>{part.slice(2,-2)}</strong>;
    if(part.startsWith('*')&&part.endsWith('*'))return <em key={i}>{part.slice(1,-1)}</em>;
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
  return <div className="message-text">{text.split('\n').map((line,i)=><div key={i}>{line?inline(line):<br/>}</div>)}</div>;
}
function App(){
  const [page,setPage]=useState('Discover'),[profile,setProfile]=useState(null),[cart,setCart]=useState(empty),[restaurants,setRestaurants]=useState([]),[filter,setFilter]=useState('All'),[query,setQuery]=useState(''),[selected,setSelected]=useState(null),[menu,setMenu]=useState([]),[drawer,setDrawer]=useState(false),[preview,setPreview]=useState(null),[modal,setModal]=useState(false),[draft,setDraft]=useState(null),[notice,setNotice]=useState(''),[orders,setOrders]=useState([]),[messages,setMessages]=useState([]),[input,setInput]=useState(''),[busy,setBusy]=useState(false),[mobileNav,setMobileNav]=useState(false);
  const [sessions,setSessions]=useState(()=>{try{return JSON.parse(localStorage.getItem('twiggy-chats')||'[]')}catch{return []}});
  const [active,setActive]=useState(null);
  useEffect(()=>{
    if(!active||busy||!messages.length)return;
    setSessions(old=>{
      const title=messages.find(m=>m.role==='user')?.content.slice(0,32)||'Food chat';
      const next=[{id:active,title,messages},...old.filter(s=>s.id!==active)].slice(0,20);
      localStorage.setItem('twiggy-chats',JSON.stringify(next));return next;
    });
  },[active,messages,busy]);
  const tell=e=>{setNotice(e.message||String(e));setTimeout(()=>setNotice(''),4500)};
  const refresh=()=>api('/cart').then(setCart).catch(tell);
  useEffect(()=>{api('/profile').then(setProfile).catch(tell);refresh()},[]);
  useEffect(()=>{if(profile)api('/restaurants?city='+encodeURIComponent(profile.city)+'&open_only=false').then(setRestaurants).catch(tell)},[profile]);
  useEffect(()=>{if(page==='Orders'){const load=()=>api('/orders').then(setOrders).catch(tell);load();const t=setInterval(load,10000);return()=>clearInterval(t)}},[page]);
  async function selectRestaurant(r){try{setSelected(r);setMenu(await api('/restaurants/'+r.id+'/menu'))}catch(e){tell(e)}}
  async function change(id,q,add=false){try{const c=await api(add?'/cart/items':'/cart/items/'+id,add?'POST':'PUT',{dish_id:id,quantity:q});setCart(c);setPreview(null);if(add)setDrawer(true)}catch(e){tell(e)}}
  async function prepare(){try{setPreview(await api('/orders/preview','POST'))}catch(e){tell(e)}}
  async function place(){try{await api('/orders','POST',{confirmation_id:preview.confirmation_id,confirm_large:preview.additional_confirmation_required});setPreview(null);setDrawer(false);setPage('Orders');refresh();tell('Order placed successfully')}catch(e){tell(e)}}
  async function save(){try{const p=await api('/profile','PUT',draft);setProfile(p);setModal(false)}catch(e){tell(e)}}
  async function send(value=input){
    if(!value.trim()||busy)return;
    if(!active)setActive(crypto.randomUUID());
    const next=[...messages,{role:'user',content:value.trim()}];
    const reply={role:'assistant',content:'',trace:[]};
    setMessages([...next,{...reply}]);setInput('');setBusy(true);setPage('Genie chat');
    try{
      const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:next.map(({role,content})=>({role,content}))})});
      if(!r.ok){const e=await r.json();throw Error(typeof e.detail==='string'?e.detail:'Chat unavailable. Please start a new chat.')}
      const reader=r.body.getReader(), decoder=new TextDecoder();let pending='';
      const event=e=>{
        if(e.type==='text')reply.content+=e.text;
        if(e.type==='error')reply.content+=' '+e.text;
        if(e.type==='trace')reply.trace=[...reply.trace,e.text];
        if(e.type==='preview'){setPreview(e.preview);setDrawer(true)}
        setMessages([...next,{...reply}]);
      };
      while(true){const {done,value}=await reader.read();if(done)break;pending+=decoder.decode(value,{stream:true});
        const lines=pending.split(String.fromCharCode(10));pending=lines.pop();for(const line of lines)if(line)event(JSON.parse(line));}
      if(pending.trim())event(JSON.parse(pending));refresh();
    }catch(e){setMessages([...next,{role:'assistant',content:e.message}])}finally{setBusy(false)}
  }
  const filtered=restaurants.filter(r=>(filter==='All'||r.cuisine.toLowerCase().includes(filter.toLowerCase()))&&(`${r.name} ${r.cuisine}`.toLowerCase().includes(query.toLowerCase()))).sort((a,b)=>Number(b.available)-Number(a.available)||b.rating-a.rating);
  const nav=[['Discover',Compass],['Genie chat',Sparkles],['Orders',ReceiptText]];
  return <div className="app"><aside className={'sidebar '+(mobileNav?'shown':'')}><div className="brand"><div className="brandmark"><Utensils size={23}/></div><div>twiggy<span>genie</span><small>FOOD ASSISTANT</small></div></div><div className="navlabel">WORKSPACE</div><nav>{nav.map(([n,I])=><button key={n} className={page===n?'active':''} onClick={()=>{setPage(n);setSelected(null);setMobileNav(false)}}><I size={19}/>{n}</button>)}</nav><div className="history"><button className="newchat" onClick={()=>{setActive(null);setMessages([]);setPage('Genie chat');setMobileNav(false)}}><Plus size={16}/> New chat</button><div className="navlabel">RECENT CHATS</div>{sessions.map(s=><button className="historyitem" key={s.id} onClick={()=>{setActive(s.id);setMessages(s.messages);setPage('Genie chat');setMobileNav(false)}}>{s.title}</button>)}</div><div className="sidebottom"><div className="sidehint"><Sparkles size={19}/><strong>Meet Genie</strong><p>Your personal food companion.</p><button onClick={()=>{setPage('Genie chat');setMobileNav(false)}}>Open chat <ArrowRight size={14}/></button></div><button className="profilebutton" onClick={()=>{setDraft({...profile,allergensText:(profile?.allergens||[]).join(', ')});setModal(true)}}><span className="avatar">{(profile?.name||'L')[0].toUpperCase()}</span><span><b>{profile?.name||'Local user'}</b><small>Profile settings</small></span><Settings size={17}/></button></div></aside>
  <main><header><button className="mobilemenu icon" onClick={()=>setMobileNav(!mobileNav)}><PanelLeft size={20}/></button><div className="location"><MapPin size={19}/><div><small>DELIVER TO</small><b>{profile?.city||'Bengaluru'}</b></div><button className="icon" aria-label="Edit delivery profile" onClick={()=>{setDraft({...profile,allergensText:(profile?.allergens||[]).join(', ')});setModal(true)}}><ChevronDown size={17}/></button></div><button className="cartbutton" onClick={()=>{setDrawer(true);setPreview(null)}}><ShoppingBag size={19}/> <span>Cart</span><b>{cart.items.reduce((a,i)=>a+i.quantity,0)}</b></button></header>
  <div className="content">{page==='Discover'&&(!selected?<><section className="hero"><div className="herotext"><div className="eyebrow"><Sparkles size={15}/> GENIE FOOD STUDIO</div><h1>What are you<br/>craving today?</h1><p>Discover delicious meals tailored to your taste, diet and budget.</p><button className="darkbutton" onClick={()=>setPage('Genie chat')}><Sparkles size={17}/> Ask Genie <ArrowRight size={16}/></button></div><div className="heroart"><Bowl hero variant={0}/><span className="artlabel"><Leaf size={14}/> Fresh picks</span></div></section>
  <div className="sectionhead"><div><div className="eyebrow muted">EXPLORE THE MENU</div><h2>Restaurants near you</h2></div><div className="search"><Search size={18}/><input placeholder="Search restaurants" value={query} onChange={e=>setQuery(e.target.value)}/></div></div>
  <div className="chips">{cuisines.map(x=><button key={x} className={filter===x?'chosen':''} onClick={()=>setFilter(x)}>{x}</button>)}</div>
  <div className="restaurantgrid">{filtered.map((r,i)=><button className="restaurantcard" key={r.id} onClick={()=>selectRestaurant(r)}><div className="cardart" style={{background:colors[i%colors.length]}}><Bowl variant={i}/><span className={'openbadge '+(!r.available?'closed':'')}><i/>{r.available?'Open now':'Closed'}</span></div><div className="cardbody"><div className="cardtitle"><h3>{r.name}</h3><span className="rating"><Star size={13} fill="currentColor"/>{r.rating}</span></div><p>{r.cuisine} · {r.city}</p><div className="cardfoot"><span><Utensils size={14}/> {r.matching_dishes} dishes</span><b>From ₹{r.starting_price}</b></div></div></button>)}</div>{!filtered.length&&<p>No restaurants match your filters.</p>}</>:<><button className="back" onClick={()=>setSelected(null)}>← Back to restaurants</button><div className="menuhead"><div><div className="eyebrow muted">RESTAURANT MENU</div><h1>{selected.name}</h1><p>{selected.cuisine} · {selected.city} · <Star size={15}/> {selected.rating}</p></div><Bowl variant={1}/></div><div className="dishgrid">{menu.map(d=><div className="dishcard" key={d.id}><div><small>{d.veg_type.toUpperCase()} · Spice {d.spice_level}/5</small><h3>{d.name}</h3><p><Clock size={14}/> {d.eta_minutes} min · ₹{d.price}</p><small>Allergens: {d.allergens.join(', ')||'None listed'}</small></div><button disabled={!d.fits_profile||!selected.available} onClick={()=>change(d.id,1,true)}><Plus size={16}/> Add</button></div>)}</div></>)}
  {page==='Genie chat'&&<><div className="eyebrow muted">YOUR FOOD ASSISTANT</div><h1 className="pagetitle">Genie chat</h1><div className="chatbox"><div className="bubble assistant"><Sparkles size={18}/> Hey! I’m Genie. Tell me what you’re craving and I’ll help you find a meal.</div>{messages.map((m,i)=><div key={i} className={'bubble '+m.role}><MessageText value={m.content}/>{m.trace?.map((t,j)=><small key={j} className="trace"><Check size={13}/> {t}</small>)}</div>)}{busy&&<div className="bubble assistant">Genie is checking the menu…</div>}</div><div className="chips">{['Find spicy vegetarian food under ₹300','Show Jain-friendly food','Find food without peanuts'].map(p=><button key={p} onClick={()=>send(p)}>{p}</button>)}</div><form className="composer" onSubmit={e=>{e.preventDefault();send()}}><input value={input} onChange={e=>setInput(e.target.value)} placeholder="Ask Genie about your meal…"/><button disabled={busy}><Send size={18}/></button></form></>}
  {page==='Orders'&&<><div className="eyebrow muted">ORDER HISTORY</div><h1 className="pagetitle">Your orders</h1>{!orders.length&&<div className="empty"><ReceiptText/><p>No orders yet. Discover a restaurant to get started.</p><button onClick={()=>setPage('Discover')}>Explore restaurants</button></div>}{orders.map(o=><div className="ordercard" key={o.id}><div className="cardtitle"><h3>{o.restaurant}</h3><span className="status">{o.status.replaceAll('_',' ')}</span></div><p>{o.items.map(d=>`${d.quantity} × ${d.name}`).join(', ')}</p><b>₹{o.total}</b>{['PLACED','ACCEPTED'].includes(o.status)&&<button onClick={()=>api('/orders/'+o.id+'/cancel','POST').then(()=>api('/orders').then(setOrders)).catch(tell)}>Cancel order</button>}</div>)}</>}
  </div></main>
  {drawer&&<div className="overlay" onMouseDown={()=>setDrawer(false)}><section className="drawer" onMouseDown={e=>e.stopPropagation()}><div className="drawerhead"><h2>{preview?'Order preview':'Your cart'}</h2><button className="icon" onClick={()=>setDrawer(false)}><X/></button></div>{!cart.items.length&&!preview?<div className="empty"><ShoppingBag/><p>Your cart is empty.</p></div>:<>{preview&&<p><b>{preview.restaurant}</b> · Estimated {preview.eta_minutes} min<br/>{preview.address||'No delivery address set'}</p>}{cart.items.map(d=><div className="cartrow" key={d.id}><div><b>{d.name}</b><small>₹{d.price} each</small></div>{!preview&&<div className="stepper"><button onClick={()=>change(d.id,d.quantity-1)}><Minus size={14}/></button>{d.quantity}<button onClick={()=>change(d.id,d.quantity+1)}><Plus size={14}/></button></div>}<b>₹{d.line_total}</b></div>)}<div className="totals"><p>Subtotal <b>₹{cart.subtotal}</b></p><p>Delivery <b>₹{cart.delivery_charge}</b></p><p className="total">Total <b>₹{cart.total}</b></p></div>{preview?<><button className="primary" onClick={place}>Confirm and place order <ArrowRight size={16}/></button><button className="secondary" onClick={()=>setPreview(null)}>Back to cart</button></>:<button className="primary" onClick={prepare}>Preview order <ArrowRight size={16}/></button>}</>}</section></div>}
  {modal&&draft&&<div className="overlay center" onMouseDown={()=>setModal(false)}><form className="modal" onMouseDown={e=>e.stopPropagation()} onSubmit={e=>{e.preventDefault();const {allergensText,...rest}=draft;setDraft({...rest,allergens:allergensText.split(',').map(s=>s.trim()).filter(Boolean)});api('/profile','PUT',{...rest,allergens:allergensText.split(',').map(s=>s.trim()).filter(Boolean)}).then(p=>{setProfile(p);setModal(false)}).catch(tell)}}><div className="drawerhead"><h2>Food profile</h2><button type="button" className="icon" onClick={()=>setModal(false)}><X/></button></div>{[['name','Name'],['city','City'],['address','Delivery address'],['allergensText','Allergens (comma separated)']].map(([k,l])=><label key={k}>{l}<input value={draft[k]||''} onChange={e=>setDraft({...draft,[k]:e.target.value})}/></label>)}<label>Diet<select value={draft.diet} onChange={e=>setDraft({...draft,diet:e.target.value})}>{['veg','nonveg','jain','eggetarian'].map(d=><option key={d}>{d}</option>)}</select></label><label>Budget (₹)<input type="number" min="1" value={draft.budget} onChange={e=>setDraft({...draft,budget:Number(e.target.value)})}/></label><button className="primary">Save profile</button></form></div>}
  {notice&&<div className="toast">{notice}</div>}</div>
}
createRoot(document.getElementById('root')).render(<App/>);
