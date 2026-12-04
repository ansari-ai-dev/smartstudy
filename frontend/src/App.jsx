import React, { useEffect, useState } from 'react';

export default function App() {
  const [status, setStatus] = useState('checking...');

  useEffect(() => {
    fetch('/api/health')
      .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then((d) => setStatus(d.status))
      .catch(() => setStatus('not reachable'));
  }, []);

  return (
    <main>
      <h1>SmartStudy</h1>
      <p>Backend: {status}</p>
    </main>
  );
}
