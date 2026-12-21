'use client';
import { useState } from 'react';
export default function Staff() {
  const [password, setPassword] = useState('');
  const [rows, setRows] = useState<Record<string, string>[]>([]);
  const [msg, setMsg] = useState('');
  async function load() {
    const r = await fetch('/api/staff/bookings', { headers: { authorization: 'Basic ' + btoa('staff:' + password) } });
    const data = r.ok ? await r.json() : [];
    setRows(data); setMsg(!r.ok ? 'Wrong password' : data.length ? '' : 'No bookings yet');
  }
  return <main><h1>Staff bookings</h1>
    <input type="password" aria-label="Staff password" value={password} onChange={e => setPassword(e.target.value)} /><button onClick={load}>View</button><p role="status">{msg}</p>
    {rows.map(r => <article key={r.reference}><b>{r.reference}</b> {r.hotel}, {r.room}<br />{r.checkin} to {r.checkout} · ${r.total}<br />Booking: {r.status} · Payment: {r.payment}</article>)}
  </main>;
}
