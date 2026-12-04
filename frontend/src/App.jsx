import { useEffect, useState } from 'react'
import { api } from './api.js'

const STATUSES = ['', 'PENDING', 'PAID', 'SHIPPED', 'DELIVERED', 'PAYMENT_FAILED', 'CANCELLED']

function ErrorBox({ error }) {
  if (!error) return null
  return (
    <div className="error">
      <strong>{error.status} {error.code}</strong> – {error.message}
      {error.requestId && <div className="reqid">Request ID: <code>{error.requestId}</code> (give this to support)</div>}
    </div>
  )
}

function Login({ onLogin }) {
  const [username, setUsername] = useState('support')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)

  async function submit(e) {
    e.preventDefault()
    setError(null)
    try {
      const res = await api('/api/auth/login', { method: 'POST', body: { username, password } })
      localStorage.setItem('token', res.token)
      localStorage.setItem('user', res.user)
      onLogin(res.user)
    } catch (err) {
      setError(err)
    }
  }

  return (
    <form className="card login" onSubmit={submit}>
      <h2>Sign in</h2>
      <label>Username<input value={username} onChange={e => setUsername(e.target.value)} /></label>
      <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} /></label>
      <button type="submit">Login</button>
      <p className="hint">Demo users: support / support123 · priya / priya123</p>
      <ErrorBox error={error} />
    </form>
  )
}

function NewOrder({ onCreated }) {
  const empty = { customerName: '', product: '', quantity: 1, amount: '' }
  const [form, setForm] = useState(empty)
  const [error, setError] = useState(null)

  async function submit(e) {
    e.preventDefault()
    setError(null)
    try {
      await api('/api/orders', {
        method: 'POST',
        body: { ...form, quantity: Number(form.quantity), amount: Number(form.amount) },
      })
      setForm(empty)
      onCreated()
    } catch (err) {
      setError(err)
    }
  }

  const set = key => e => setForm({ ...form, [key]: e.target.value })
  return (
    <form className="card row" onSubmit={submit}>
      <input placeholder="Customer" value={form.customerName} onChange={set('customerName')} />
      <input placeholder="Product" value={form.product} onChange={set('product')} />
      <input type="number" min="1" placeholder="Qty" value={form.quantity} onChange={set('quantity')} />
      <input type="number" step="0.01" placeholder="Amount" value={form.amount} onChange={set('amount')} />
      <button type="submit">Create order</button>
      <ErrorBox error={error} />
    </form>
  )
}

function Orders() {
  const [orders, setOrders] = useState([])
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [selected, setSelected] = useState(null)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      setOrders(await api('/api/orders' + (status ? `?status=${status}` : '')))
    } catch (err) {
      setError(err)
    } finally {
      setLoading(false)
    }
  }

  async function open(id) {
    setError(null)
    try {
      const order = await api(`/api/orders/${id}`)
      const payments = await api(`/api/orders/${id}/payments`)
      setSelected({ ...order, payments })
    } catch (err) {
      setError(err)
    }
  }

  async function pay(id) {
    setError(null)
    try {
      await api(`/api/orders/${id}/pay`, { method: 'POST' })
      await load()
      if (selected?.id === id) await open(id)
    } catch (err) {
      setError(err)
      await load()
    }
  }

  useEffect(() => { load() }, [status])

  return (
    <>
      <NewOrder onCreated={load} />
      <div className="toolbar">
        <label>Status filter{' '}
          <select value={status} onChange={e => setStatus(e.target.value)}>
            {STATUSES.map(s => <option key={s} value={s}>{s || 'All'}</option>)}
          </select>
        </label>
        <button onClick={load}>Refresh</button>
        {loading && <span className="loading">Loading…</span>}
      </div>
      <ErrorBox error={error} />
      <table>
        <thead><tr><th>ID</th><th>Customer</th><th>Product</th><th>Qty</th><th>Amount</th><th>Status</th><th></th></tr></thead>
        <tbody>
          {orders.map(o => (
            <tr key={o.id}>
              <td><a href="#" onClick={e => { e.preventDefault(); open(o.id) }}>#{o.id}</a></td>
              <td>{o.customerName}</td><td>{o.product}</td><td>{o.quantity}</td>
              <td>€{Number(o.amount).toFixed(2)}</td>
              <td><span className={`badge ${o.status}`}>{o.status}</span></td>
              <td>{['PENDING', 'PAYMENT_FAILED'].includes(o.status) && <button onClick={() => pay(o.id)}>Pay</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {selected && (
        <div className="card">
          <h3>Order #{selected.id} <button className="link" onClick={() => setSelected(null)}>close</button></h3>
          <p>{selected.customerName} · {selected.product} · status <b>{selected.status}</b></p>
          <p>Created {new Date(selected.createdAt).toLocaleString()} · Updated {new Date(selected.updatedAt).toLocaleString()}</p>
          <h4>Payments</h4>
          {selected.payments.length === 0 ? <p>No payment attempts.</p> : (
            <ul>{selected.payments.map(p => (
              <li key={p.id}>{p.status} €{Number(p.amount).toFixed(2)} via {p.provider}{p.errorCode && ` – ${p.errorCode}`} at {new Date(p.createdAt).toLocaleString()}</li>
            ))}</ul>
          )}
        </div>
      )}
    </>
  )
}

export default function App() {
  const [user, setUser] = useState(localStorage.getItem('token') ? localStorage.getItem('user') : null)
  const [notice, setNotice] = useState(null)

  useEffect(() => {
    const expired = () => { setUser(null); setNotice('Your session expired. Please log in again.') }
    window.addEventListener('session-expired', expired)
    return () => window.removeEventListener('session-expired', expired)
  }, [])

  async function logout() {
    await api('/api/auth/logout', { method: 'POST' }).catch(() => {})
    localStorage.removeItem('token')
    setUser(null)
  }

  return (
    <div className="app">
      <header>
        <h1>Order Portal</h1>
        {user && <span>Logged in as {user} <button className="link" onClick={logout}>logout</button></span>}
      </header>
      {notice && <div className="notice">{notice}</div>}
      {user ? <Orders /> : <Login onLogin={u => { setUser(u); setNotice(null) }} />}
    </div>
  )
}
