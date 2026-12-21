'use client';
import { useEffect, useRef, useState, FormEvent } from 'react';
type Room = { id: number; name: string; rate: number; total: number };
type Hotel = { id: number; name: string; city: string; lat: number; lng: number; amenities: string[]; rooms: Room[]; from: number };
type Booking = { reference: string; hotel: string; room: string; total: number; status: string };
const day = (n: number) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
const post = async (url: string, body: unknown) => {
  const r = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || 'Please check your details and dates.');
  return j;
};
export default function Page() {
  const [f, setF] = useState({ city: 'Lisbon', checkin: day(7), checkout: day(9), guests: '2', max_price: '', amenity: '', sort: 'asc' });
  const [hotels, setHotels] = useState<Hotel[]>([]);
  const [msg, setMsg] = useState('Loading…');
  const [open, setOpen] = useState(0);
  const [pick, setPick] = useState<{ hotel: Hotel; room: Room; key: string } | null>(null);
  const [booking, setBooking] = useState<Booking | null>(null);
  const box = useRef<HTMLDivElement>(null);
  async function load() {
    setMsg('Loading…'); setPick(null); setBooking(null);
    const q = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
    const r = await fetch('/api/hotels?' + q).catch(() => null);
    const data: Hotel[] = r?.ok ? await r.json() : [];
    setHotels(data);
    setMsg(!r?.ok ? 'Search failed. Check your dates.' : data.length ? '' : 'No stays match. Raise the price or change dates.');
  }
  useEffect(() => { load(); }, [f]);
  useEffect(() => {
    let map: import('leaflet').Map | undefined, gone = false;
    import('leaflet').then(L => {
      if (gone || !box.current) return;
      map = L.map(box.current).setView([30, 0], 2);
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '© OpenStreetMap contributors' }).addTo(map);
      for (const h of hotels) L.circleMarker([h.lat, h.lng], { radius: open === h.id ? 14 : 8 }).addTo(map).bindTooltip(`${h.name} $${h.from}`).on('click', () => setOpen(h.id));
      if (hotels.length) map.fitBounds(hotels.map(h => [h.lat, h.lng] as [number, number]), { padding: [30, 30], maxZoom: 14 });
    });
    return () => { gone = true; map?.remove(); };
  }, [hotels, open]);
  async function plan(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      const r = await post('/api/plan', { ...f, text: new FormData(e.currentTarget).get('text') });
      setHotels(r.hotels); setMsg(r.message);
    } catch (x) { setMsg((x as Error).message); }
  }
  async function checkout(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    try {
      setBooking(await post('/api/bookings', { ...f, ...Object.fromEntries(new FormData(e.currentTarget)), room: pick!.room.id, key: pick!.key }));
      setMsg('Room held for 10 minutes.');
    } catch (x) { setMsg((x as Error).message); }
  }
  async function pay(outcome: string) {
    try { setBooking(await post(`/api/bookings/${booking!.reference}/pay`, { outcome })); setMsg(''); }
    catch (x) { setMsg((x as Error).message); }
  }
  const field = (name: keyof typeof f, type: string) => <label>{name.replace('_', ' ')}<input type={type} value={f[name]} onChange={e => setF({ ...f, [name]: e.target.value })} /></label>;
  const select = (name: keyof typeof f, list: string[]) => <label>{name}<select value={f[name]} onChange={e => setF({ ...f, [name]: e.target.value })}>{list.map(o => <option key={o} value={o}>{o || 'any'}</option>)}</select></label>;
  return <main>
    <h1>StayPilot</h1><p>Fictional hotels. USD. <a href="/staff">Staff view</a></p>
    {!booking && <>
      {select('city', ['Lisbon', 'Kyoto', 'Oaxaca'])}{field('checkin', 'date')}{field('checkout', 'date')}{field('guests', 'number')}
      {field('max_price', 'number')}{select('amenity', ['', 'quiet', 'pool', 'breakfast'])}{select('sort', ['asc', 'desc'])}
      <form onSubmit={plan}><input name="text" aria-label="Trip planner request" required size={40} placeholder="Quiet hotel in Lisbon under $180" /><button>Plan (local demo mode)</button></form>
    </>}
    <p role="status">{msg}</p>
    {booking ? <article>
      <h2>{booking.status === 'confirmed' ? 'Booking confirmed' : booking.status === 'failed' ? 'Payment failed' : 'Review and pay'}</h2>
      <p>{booking.reference}<br />{booking.hotel}, {booking.room}<br />{f.checkin} to {f.checkout}<br />Total ${booking.total} (no extra taxes or fees in this demo)</p>
      {booking.status === 'pending' && <><p><b>SIMULATED PAYMENT. No card, no charge.</b></p><button onClick={() => pay('success')}>Simulate success</button><button onClick={() => pay('failure')}>Simulate failure</button></>}
      <button onClick={load}>Back to search</button>
    </article> : pick ? <form onSubmit={checkout}>
      <h2>{pick.hotel.name}, {pick.room.name}</h2><p>${pick.room.rate} a night, total ${pick.room.total}</p>
      <input name="guest" aria-label="Guest name" defaultValue="Sample Guest" required /><input name="email" aria-label="Email" type="email" defaultValue="guest@example.com" required />
      <button>Hold room</button><button type="button" onClick={() => setPick(null)}>Cancel</button>
    </form> : null}
    <div className="split" style={{ display: booking ? 'none' : undefined }}>
      <section>{hotels.map(h => <article key={h.id}>
        <h2>{h.name}</h2><p>{h.city} · {h.amenities.join(', ')} · from ${h.from}</p>
        <button aria-expanded={open === h.id} onClick={() => setOpen(open === h.id ? 0 : h.id)}>Rooms</button>
        {open === h.id && h.rooms.map(r => <p key={r.id}>{r.name}: ${r.rate}/night, ${r.total} total <button onClick={() => { setPick({ hotel: h, room: r, key: crypto.randomUUID() }); scrollTo(0, 0); }}>Select</button></p>)}
      </article>)}</section>
      <div id="map" ref={box} />
    </div>
  </main>;
}
