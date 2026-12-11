import { useCallback, useEffect, useMemo, useState } from 'react'
import { ArrowDownUp, ArrowRight, CalendarDays, Check, ChevronDown, CircleHelp, Clock3, Compass, LogOut, MapPin, Minus, Plus, Search, ShieldCheck, Sparkles, Ticket, TicketCheck, X } from 'lucide-react'

const categories = ['All events', 'Music', 'Arts & theatre', 'Food & drink', 'Sports', 'Ideas & learning']
const categoryKey = { 'Arts & theatre': 'theatre', 'Food & drink': 'food', 'Ideas & learning': 'conference' }
const colors = { concert: ['#e8a846', '#b73d2d'], music: ['#e8a846', '#b73d2d'], theatre: ['#5d667c', '#272d3b'], sports: ['#82a274', '#344d38'], conference: ['#7b789e', '#403f69'], food: ['#db9167', '#803c27'] }
const art = {
  concert: ['♪', 'music'], music: ['♫', 'music'], theatre: ['✳', 'theatre'], sports: ['◈', 'sports'], conference: ['✷', 'ideas'], food: ['✿', 'food'],
}
const api = async (path, { token, ...options } = {}) => {
  const response = await fetch(path, { ...options, headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers } })
  const body = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) throw new Error(body?.detail || 'Something went wrong. Please try again.')
  return body
}
const money = amount => new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 }).format(amount)
const dateParts = value => {
  const date = new Date(value)
  return { month: date.toLocaleDateString('en-US', { month: 'short' }).toUpperCase(), day: date.toLocaleDateString('en-US', { day: '2-digit' }), full: date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' }), time: date.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }) }
}

function Brand() { return <a href="#home" className="brand" aria-label="Evently home"><span className="brand-glyph">e<span>.</span></span><span>evently</span></a> }

function AuthModal({ close, onAuth }) {
  const [mode, setMode] = useState('login'), [email, setEmail] = useState(''), [password, setPassword] = useState(''), [busy, setBusy] = useState(false), [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    try { const result = await api(`/api/auth/${mode === 'login' ? 'login' : 'register'}`, { method: 'POST', body: JSON.stringify({ email, password }) }); onAuth(result) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <div className="modal-backdrop" onMouseDown={e => e.target === e.currentTarget && close()}><section className="modal auth-modal" role="dialog" aria-modal="true" aria-labelledby="auth-title">
    <button className="icon-button modal-close" onClick={close} aria-label="Close"><X size={19}/></button><div className="auth-mark"><Ticket size={21}/></div>
    <p className="eyebrow">A little more life, live</p><h2 id="auth-title">{mode === 'login' ? 'Welcome back.' : 'Make room for more.'}</h2><p className="muted">{mode === 'login' ? 'Sign in to pick up where the good stuff happens.' : 'Create an account and find your people.'}</p>
    <form onSubmit={submit} className="auth-form"><label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></label><label>Password<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} minLength="10" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="At least 10 characters"/></label>
    {error && <div className="error-box" role="alert">{error}</div>}<button className="button button-dark full-button" disabled={busy}>{busy?'Just a moment…':mode==='login'?'Sign in':'Create account'}<ArrowRight size={17}/></button></form>
    <p className="auth-toggle">{mode==='login'?"New to Evently?":"Already have an account?"} <button onClick={()=>{setMode(mode==='login'?'register':'login');setError('')}}>{mode==='login'?'Create an account':'Sign in'}</button></p>
  </section></div>
}

function EventArtwork({ event, className='' }) {
  const [a,b]=colors[event.category] || colors.concert
  return <div className={`event-art art-${art[event.category]?.[1]||'music'} ${className}`} style={{'--art-a':a,'--art-b':b}} aria-hidden="true">
    <div className="art-glow"/><span className="art-sun"/><span className="art-orbit orbit-one"/><span className="art-orbit orbit-two"/>
    <span className="art-glyph">{art[event.category]?.[0]||'✴'}</span><span className="art-code">{event.code}</span>
  </div>
}

function EventCard({ event, index, user, onBook, onManage }) {
  const [count,setCount]=useState(1), date=dateParts(event.starts_at), started=new Date(event.starts_at)<=new Date(), out=event.seats_available===0
  return <article className={`event-card card-in card-delay-${index%4}`}>
    <div className="event-media"><EventArtwork event={event}/><span className={`event-tag tag-${event.category}`}>{event.category}</span><span className="date-stamp"><b>{date.month}</b><strong>{date.day}</strong></span>
      {user?.role==='admin'&&<button className="manage-chip" onClick={()=>onManage(event)}>Edit event</button>}
    </div>
    <div className="event-info"><div className="event-type">{event.category} <span>·</span> <span className="event-code">{event.code}</span></div><h3>{event.name}</h3><div className="event-meta"><span><MapPin size={14}/>{event.venue}</span><span><Clock3 size={14}/>{date.time}</span></div>
      <div className="card-bottom"><div><b className="ticket-price">{money(event.ticket_price)}</b><span className="price-caption"> / ticket</span><div className={`availability ${out?'sold-out':''}`}>{out?'Sold out':`${event.seats_available} spots left`}</div></div>
        <div className="card-actions">{user&&<div className="stepper"><button aria-label="Remove one ticket" disabled={count<=1} onClick={()=>setCount(count-1)}><Minus size={14}/></button><span>{count}</span><button aria-label="Add one ticket" disabled={count>=event.seats_available} onClick={()=>setCount(count+1)}><Plus size={14}/></button></div>}
          <button disabled={out||started} className="book-button" title={started?'This event has started':undefined} onClick={()=>onBook(event,count)}>{out?'Full':started?'Started':'Book'}{!out&&!started&&<ArrowRight size={15}/>}</button></div>
      </div>
    </div>
  </article>
}

function AdminModal({ event, onClose, onSaved, onDeleted, token }) {
  const [form,setForm]=useState(event?{...event,starts_at:new Date(event.starts_at).toISOString().slice(0,16)}:{code:'',name:'',venue:'',category:'concert',starts_at:'',ticket_price:'',seats_available:50}),[seats,setSeats]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const change=e=>setForm({...form,[e.target.name]:e.target.value})
  async function save(e){e.preventDefault();setBusy(true);setError('');const payload={...form,ticket_price:Number(form.ticket_price),seats_available:Number(form.seats_available),starts_at:new Date(form.starts_at).toISOString()};try{const saved=await api(event?`/api/events/${event.id}`:'/api/events',{token,method:event?'PUT':'POST',body:JSON.stringify(payload)});onSaved(saved)}catch(err){setError(err.message)}finally{setBusy(false)}}
  async function addSeats(){setBusy(true);setError('');try{const saved=await api(`/api/events/${event.id}/add-seats`,{token,method:'POST',body:JSON.stringify({seats:Number(seats)})});onSaved(saved)}catch(err){setError(err.message)}finally{setBusy(false)}}
  async function remove(){if(!window.confirm('Delete this event? This cannot be undone.'))return;setBusy(true);try{await api(`/api/events/${event.id}`,{token,method:'DELETE'});onDeleted(event.id)}catch(err){setError(err.message)}finally{setBusy(false)}}
  return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><section className="modal admin-modal" role="dialog" aria-modal="true" aria-labelledby="admin-title"><button className="icon-button modal-close" onClick={onClose} aria-label="Close"><X size={19}/></button><p className="eyebrow">Administrator workspace</p><h2 id="admin-title">{event?'Shape the details.':'Put something on.'}</h2><form className="admin-form" onSubmit={save}>
    {[['code','Event code','text'],['name','Event name','text'],['venue','Venue','text']].map(([name,label,type])=><label key={name}>{label}<input name={name} required maxLength={name==='code'?40:160} value={form[name]} onChange={change}/></label>)}
    <div className="field-row"><label>Category<select name="category" value={form.category} onChange={change}>{['concert','music','theatre','sports','conference','food'].map(c=><option key={c}>{c}</option>)}</select></label><label>Starts at<input type="datetime-local" name="starts_at" required value={form.starts_at} onChange={change}/></label></div>
    <div className="field-row"><label>Ticket price<input name="ticket_price" type="number" min="0" step="0.01" required value={form.ticket_price} onChange={change}/></label><label>Seats available<input name="seats_available" type="number" min="0" step="1" required value={form.seats_available} onChange={change}/></label></div>
    {error&&<div className="error-box" role="alert">{error}</div>}<button className="button button-dark full-button" disabled={busy}>{busy?'Saving…':event?'Save changes':'Create event'}<ArrowRight size={17}/></button>
    </form>{event&&<div className="admin-extra"><label>Add more seats<input type="number" min="1" step="1" value={seats} onChange={e=>setSeats(e.target.value)} placeholder="Number of seats"/></label><button disabled={busy||!seats} className="button button-outline" onClick={addSeats}>Add seats</button><button disabled={busy} className="delete-link" onClick={remove}>Delete event</button></div>}
  </section></div>
}

function App() {
  const [session,setSession]=useState(()=>{try{return JSON.parse(localStorage.getItem('evently_session'))}catch{return null}}),[events,setEvents]=useState([]),[bookings,setBookings]=useState([]),[page,setPage]=useState('discover'),[category,setCategory]=useState('All events'),[search,setSearch]=useState(''),[filtersOpen,setFiltersOpen]=useState(false),[minPrice,setMinPrice]=useState(''),[maxPrice,setMaxPrice]=useState(''),[dateFrom,setDateFrom]=useState(''),[dateTo,setDateTo]=useState(''),[authOpen,setAuthOpen]=useState(false),[adminEvent,setAdminEvent]=useState(null),[adminOpen,setAdminOpen]=useState(false),[toast,setToast]=useState(''),[loading,setLoading]=useState(true),[loadError,setLoadError]=useState('')
  const token=session?.access_token,user=session?.user
  const loadEvents=useCallback(async()=>{setLoading(true);setLoadError('');try{const path=page==='discover'?'/api/events':'/api/events';setEvents(await api(path))}catch(e){setLoadError(e.message)}finally{setLoading(false)}},[page])
  const loadBookings=useCallback(async()=>{if(!token)return;try{setBookings(await api('/api/bookings/me',{token}))}catch(e){if(e.message.includes('token'))logout()}},[token])
  useEffect(()=>{loadEvents()},[loadEvents]);useEffect(()=>{loadBookings()},[loadBookings])
  useEffect(()=>{if(!toast)return;const t=setTimeout(()=>setToast(''),3200);return()=>clearTimeout(t)},[toast])
  function logout(){setSession(null);localStorage.removeItem('evently_session');setBookings([]);setPage('discover');setToast('You’ve been signed out.')}
  function signedIn(result){setSession(result);localStorage.setItem('evently_session',JSON.stringify(result));setAuthOpen(false);setToast(`Good to see you, ${result.user.email.split('@')[0]}.`)}
  const visible=useMemo(()=>events.filter(e=>{
    const selected=category==='All events'?null:(categoryKey[category]||category.split(' ')[0].toLowerCase())
    const matchText=`${e.name} ${e.venue} ${e.category} ${e.code}`.toLowerCase().includes(search.toLowerCase())
    const categoryMatch=!selected||e.category===selected||e.category.includes(selected)||(selected==='music'&&e.category==='concert')
    const when=new Date(e.starts_at).getTime()
    return categoryMatch&&matchText&&(minPrice===''||e.ticket_price>=Number(minPrice))&&(maxPrice===''||e.ticket_price<=Number(maxPrice))&&(!dateFrom||when>=new Date(`${dateFrom}T00:00:00`).getTime())&&(!dateTo||when<=new Date(`${dateTo}T23:59:59`).getTime())
  }),[events,category,search,minPrice,maxPrice])
  async function book(event,count){if(!user){setAuthOpen(true);return}try{await api(`/api/events/${event.id}/book`,{token,method:'POST',body:JSON.stringify({tickets:count})});setToast(`You’re going to ${event.name}.`);loadEvents();loadBookings()}catch(e){setToast(e.message)}}
  async function cancel(booking){try{await api(`/api/bookings/${booking.id}/cancel`,{token,method:'POST'});setToast('Booking cancelled. Your seats are back.');loadBookings();loadEvents()}catch(e){setToast(e.message)}}
  function saveEvent(saved){setEvents(list=>{const exists=list.some(e=>e.id===saved.id);return exists?list.map(e=>e.id===saved.id?saved:e):[...list,saved].sort((a,b)=>new Date(a.starts_at)-new Date(b.starts_at))});setAdminOpen(false);setAdminEvent(null);setToast('Event details saved.')}
  const upcomingBookings=bookings.filter(b=>b.status==='confirmed'&&new Date(b.event.starts_at)>new Date())
  return <div id="home" className="app-shell antialiased"><header className="topbar"><div className="topbar-inner"><Brand/><nav className="main-nav"><button className={page==='discover'?'nav-active':''} onClick={()=>setPage('discover')}>Discover</button>{user&&<button className={page==='bookings'?'nav-active':''} onClick={()=>setPage('bookings')}>My tickets{upcomingBookings.length>0&&<span className="nav-count">{upcomingBookings.length}</span>}</button>}</nav><div className="top-actions">{user?.role==='admin'&&<button className="admin-label" onClick={()=>{setAdminEvent(null);setAdminOpen(true)}}><ShieldCheck size={15}/>Admin</button>}{user?<button className="user-pill" onClick={logout}><span className="avatar">{user.email[0].toUpperCase()}</span><span className="user-email">{user.email.split('@')[0]}</span><LogOut size={14}/></button>:<button className="button button-dark sign-in transition-colors duration-200" onClick={()=>setAuthOpen(true)}>Sign in <ArrowRight size={15}/></button>}<button className="mobile-menu" onClick={()=>setPage(page==='discover'?'bookings':'discover')} aria-label="Switch page"><ChevronDown/></button></div></div></header>
  <main>
  {page==='discover'?<><section className="hero"><div className="hero-copy"><div className="hero-kicker"><span className="live-dot"/>THE CITY IS YOURS</div><h1>Make a night<br/>of <span>something.</span></h1><p>Good things happen when you show up. Find the gigs, gatherings, and one-of-a-kind nights happening around you.</p><div className="hero-note"><Sparkles size={15}/><span>Little moments. Big stories.</span></div></div><div className="hero-art" aria-hidden="true"><div className="hero-spark hero-spark-a">✳</div><div className="hero-spark hero-spark-b">✦</div><div className="hero-arch"><div className="hero-inner"><div className="hero-ticket">ADMIT ONE<span>TONIGHT ONLY</span></div><div className="hero-figure">✳</div></div></div><span className="hero-side-note">GOOD EVENINGS, GREAT COMPANY ↗</span><div className="hero-caption"><span>01</span> YOUR NEXT STORY STARTS HERE</div></div></section>
    <section className="discovery content-width"><div className="section-intro"><div><p className="eyebrow">A reason to get out</p><h2>On the calendar<span>.</span></h2></div><div className="event-total"><b>{events.length.toString().padStart(2,'0')}</b><span>handpicked<br/>happenings</span></div></div>
      <div className="search-tools"><div className="search-box"><Search size={19}/><input aria-label="Search events" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Try “live music” or “downtown”…"/><kbd>⌘ K</kbd></div><button className={`filter-toggle ${filtersOpen?'filter-active':''}`} onClick={()=>setFiltersOpen(!filtersOpen)}><ArrowDownUp size={15}/><span>Filters</span></button></div>
      {filtersOpen&&<div className="advanced-filters"><span className="filter-label">PRICE</span><label className="filter-input"><span className="currency">₹</span><input aria-label="Minimum price" type="number" min="0" placeholder="Min" value={minPrice} onChange={e=>setMinPrice(e.target.value)}/></label><span className="range-to">TO</span><label className="filter-input"><span className="currency">₹</span><input aria-label="Maximum price" type="number" min="0" placeholder="Max" value={maxPrice} onChange={e=>setMaxPrice(e.target.value)}/></label><span className="filter-label date-label">DATES</span><label className="date-input"><CalendarDays size={13}/><input aria-label="Date from" type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)}/></label><span className="range-to">TO</span><label className="date-input"><CalendarDays size={13}/><input aria-label="Date to" type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)}/></label><button onClick={()=>{setMinPrice('');setMaxPrice('');setDateFrom('');setDateTo('')}}>Clear all</button></div>}
      <div className="category-row">{categories.map(item=><button key={item} className={category===item?'category-active':''} onClick={()=>setCategory(item)}>{item}</button>)}</div>
      {loadError?<div className="empty-state"><CircleHelp size={34}/><h3>We couldn’t get the listings.</h3><p>{loadError} Make sure the API is running, then try again.</p><button className="button button-outline" onClick={loadEvents}>Try again</button></div>:loading?<div className="loading-state"><div className="loader"/><span>Finding the good stuff…</span></div>:visible.length?<div className="event-grid">{visible.map((event,i)=><EventCard key={event.id} event={event} index={i} user={user} onBook={book} onManage={event=>{setAdminEvent(event);setAdminOpen(true)}}/>)}</div>:<div className="empty-state"><Compass size={36}/><h3>{events.length?'Nothing on this page yet.':'The calendar’s waiting.'}</h3><p>{events.length?'Try another search or category.':'A little quiet before the next great night.'}</p>{(search||category!=='All events'||minPrice||maxPrice||dateFrom||dateTo)&&<button className="button button-outline" onClick={()=>{setSearch('');setCategory('All events');setMinPrice('');setMaxPrice('');setDateFrom('');setDateTo('')}}>Clear filters</button>}</div>}
    </section><section className="closing-band"><div><div className="closing-icon"><TicketCheck size={22}/></div><p className="eyebrow">A good one is out there</p><h2>Pick a date.<br/><span>Make a memory.</span></h2></div><button className="button button-light" onClick={()=>document.querySelector('.discovery')?.scrollIntoView({behavior:'smooth'})}>See what’s on <ArrowRight size={16}/></button><span className="closing-decoration">✳</span></section></>:<section className="booking-page content-width"><div className="section-intro"><div><p className="eyebrow">All your good nights</p><h2>My tickets<span>.</span></h2></div><button className="back-link" onClick={()=>setPage('discover')}><ArrowRight size={16}/>Discover events</button></div>{!user?<div className="empty-state"><Ticket size={36}/><h3>Your next night starts here.</h3><p>Sign in to see your tickets and plans.</p><button className="button button-dark" onClick={()=>setAuthOpen(true)}>Sign in <ArrowRight size={16}/></button></div>:bookings.length?<div className="booking-list">{bookings.map(booking=><article className={`booking-row ${booking.status==='cancelled'?'booking-cancelled':''}`} key={booking.id}><div className="booking-date"><b>{dateParts(booking.event.starts_at).month}</b><strong>{dateParts(booking.event.starts_at).day}</strong></div><EventArtwork event={booking.event} className="booking-art"/><div className="booking-details"><div className="event-type">{booking.event.category} · {booking.event.code}</div><h3>{booking.event.name}</h3><div className="event-meta"><span><MapPin size={14}/>{booking.event.venue}</span><span><Clock3 size={14}/>{dateParts(booking.event.starts_at).full}, {dateParts(booking.event.starts_at).time}</span></div></div><div className="booking-count"><b>{booking.tickets}</b><span>{booking.tickets===1?'ticket':'tickets'}</span></div><div className="booking-total"><b>{money(booking.total_price)}</b><span className={`booking-status status-${booking.status}`}>{booking.status}</span></div>{booking.status==='confirmed'&&new Date(booking.event.starts_at)>new Date()&&<button className="cancel-booking" onClick={()=>cancel(booking)}>Cancel</button>}</article>)}</div>:<div className="empty-state"><Ticket size={36}/><h3>No tickets in your pocket yet.</h3><p>It’s a good time to find your next night out.</p><button className="button button-dark" onClick={()=>setPage('discover')}>Explore events <ArrowRight size={16}/></button></div>}</section>}
  </main><footer className="footer"><div className="footer-inner"><Brand/><span>Made for the moments in between.</span><span>© 2026 Evently</span></div></footer>
  {authOpen&&<AuthModal close={()=>setAuthOpen(false)} onAuth={signedIn}/>} {adminOpen&&<AdminModal event={adminEvent} token={token} onClose={()=>{setAdminOpen(false);setAdminEvent(null)}} onSaved={saveEvent} onDeleted={id=>{setEvents(e=>e.filter(x=>x.id!==id));setAdminOpen(false);setAdminEvent(null);setToast('Event deleted.')}}/>}{toast&&<div className="toast" role="status"><Check size={17}/>{toast}</div>}
  </div>
}

export default App
