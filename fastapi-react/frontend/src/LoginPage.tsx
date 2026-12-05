import { useState, type FormEvent } from 'react'
import { Activity, ArrowUpRight, Cpu, Eye, EyeOff, LockKeyhole, Network, Server } from 'lucide-react'
import { useAuth } from './AuthContext'
import './login.css'

export default function LoginPage() {
  const { signIn } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await signIn(username, password)
      setPassword('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to sign in')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="login-screen">
      <div className="login-art" aria-hidden="true">
        <div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" />
        <div className="art-node node-a"><Network size={20} /></div>
        <div className="art-node node-b"><Server size={20} /></div>
        <div className="art-node node-c"><Cpu size={20} /></div>
        <div className="art-center"><Activity size={38} /><span>NETPULSE</span></div>
        <div className="art-caption">Network operations<br />at a glance</div>
      </div>
      <section className="login-panel">
        <div className="brand-lockup"><span className="brand-mark"><Activity size={18} /></span><span>NETPULSE <small>OPERATIONS</small></span></div>
        <div className="login-copy"><p className="eyebrow">SECURE WORKSPACE</p><h1>Good to have<br />you back.</h1><p>Sign in to your network operations console.</p></div>
        <form onSubmit={submit} className="login-form">
          <label htmlFor="username">Username</label>
          <input id="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required />
          <label htmlFor="password">Password</label>
          <div className="password-field"><input id="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required /><button className="password-toggle" type="button" title={showPassword ? 'Hide password' : 'Show password'} aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword((value) => !value)}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <button className="primary-button login-submit" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'} <ArrowUpRight size={17} /></button>
        </form>
        <div className="login-foot"><LockKeyhole size={14} /> Secure session · Access is role controlled</div>
      </section>
    </main>
  )
}
