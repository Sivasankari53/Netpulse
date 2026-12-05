import { useEffect, useState, type Dispatch, type FormEvent, type SetStateAction } from 'react'
import {
  Activity, AlertTriangle, ArrowDownToLine, ArrowUpRight, Check, ChevronDown,
  CircleHelp, Cpu, FilterX, Gauge, LogOut, Network, Plus, Search,
  Server, ShieldCheck, X,
} from 'lucide-react'
import { api, ApiError, type Device, type DeviceAnalytics, type DeviceStatus, type DeviceSummary, type DeviceType, type UserProfile } from './api'
import { useAuth } from './AuthContext'
import LoginPage from './LoginPage'
import './navigation.css'

type Session = { token: string; profile: UserProfile }
type DeviceForm = { device_id: string; name: string; device_type: DeviceType; ip_address: string; status: DeviceStatus }

const emptyForm: DeviceForm = { device_id: '', name: '', device_type: 'router', ip_address: '', status: 'online' }
const deviceLabels: Record<DeviceType, string> = { router: 'Router', switch: 'Switch', server: 'Server' }

function App() {
  const { session, setSession } = useAuth()
  return session ? <Dashboard session={session} setSession={setSession} /> : <LoginPage />
}

function Dashboard({ session, setSession }: { session: Session; setSession: Dispatch<SetStateAction<Session | null>> }) {
  const [devices, setDevices] = useState<Device[]>([])
  const [summary, setSummary] = useState<DeviceSummary | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('all')
  const [deviceType, setDeviceType] = useState('all')
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [activeSection, setActiveSection] = useState('overview')
  const isAdmin = session.profile.role === 'admin'

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (status !== 'all') params.set('status', status)
    if (deviceType !== 'all') params.set('device_type', deviceType)
    const suffix = params.size ? `?${params.toString()}` : ''
    setBusy(true)
    setError('')
    Promise.all([
      api<Device[]>(`/devices${suffix}`, session.token, { signal: controller.signal }),
      api<DeviceSummary>('/devices/summary', session.token, { signal: controller.signal }),
      api<DeviceAnalytics>('/analytics/devices', session.token, { signal: controller.signal }),
    ]).then(([inventory, totals, insights]) => {
      setDevices(inventory)
      setSummary(totals)
      setAnalytics(insights)
    }).catch((reason: unknown) => {
      if (controller.signal.aborted) return
      if (reason instanceof ApiError && reason.status === 401) setSession(null)
      else setError(reason instanceof Error ? reason.message : 'Unable to load the dashboard')
    }).finally(() => {
      if (!controller.signal.aborted) setBusy(false)
    })
    return () => controller.abort()
  }, [session.token, search, status, deviceType, refresh, setSession])

  useEffect(() => {
    const sections = document.querySelectorAll<HTMLElement>('[data-nav-section]')
    const observer = new IntersectionObserver((entries) => {
      const current = entries
        .filter((entry) => entry.isIntersecting)
        .sort((first, second) => first.boundingClientRect.top - second.boundingClientRect.top)[0]
      if (current) setActiveSection((current.target as HTMLElement).dataset.navSection ?? 'overview')
    }, { rootMargin: '-16% 0px -68% 0px', threshold: 0 })
    sections.forEach((section) => observer.observe(section))
    return () => observer.disconnect()
  }, [])

  async function addDevice(form: DeviceForm) {
    try {
      await api<Device>('/devices', session.token, { method: 'POST', body: JSON.stringify(form) })
      setModalOpen(false)
      setNotice(`${form.name} added to inventory`)
      setRefresh((value) => value + 1)
      window.setTimeout(() => setNotice(''), 3500)
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) setSession(null)
      throw reason
    }
  }

  async function changeStatus(device: Device, nextStatus: DeviceStatus) {
    try {
      await api<Device>(`/devices/${encodeURIComponent(device.device_id)}/status`, session.token, {
        method: 'PATCH', body: JSON.stringify({ status: nextStatus }),
      })
      setRefresh((value) => value + 1)
      setNotice(`${device.device_id} is now ${nextStatus}`)
      window.setTimeout(() => setNotice(''), 3500)
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) setSession(null)
      else setError(reason instanceof Error ? reason.message : 'Status update failed')
    }
  }

  function clearFilters() {
    setSearch('')
    setStatus('all')
    setDeviceType('all')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand-lockup sidebar-brand" href="#overview"><span className="brand-mark"><Activity size={18} /></span><span>NETPULSE <small>OPERATIONS</small></span></a>
        <div className="workspace-label">WORKSPACE</div>
        <a href="#overview" className={`nav-item ${activeSection === 'overview' ? 'active' : ''}`} onClick={() => setActiveSection('overview')}><Gauge size={17} /> Overview</a>
        <a href="#inventory" className={`nav-item ${activeSection === 'inventory' ? 'active' : ''}`} onClick={() => setActiveSection('inventory')}><Network size={17} /> Device inventory <span className="nav-count">{summary?.total_devices ?? '—'}</span></a>
        <a href="#analytics" className={`nav-item ${activeSection === 'analytics' ? 'active' : ''}`} onClick={() => setActiveSection('analytics')}><Activity size={17} /> Analytics</a>
        <div className="sidebar-bottom">
          <div className="health-tile"><span className="health-dot" /><span><b>API connected</b><small>Local environment</small></span><Check size={15} /></div>
          <div className="user-card"><div className="avatar">{session.profile.username.slice(0, 1).toUpperCase()}</div><div className="user-meta"><b>{session.profile.username}</b><small>{session.profile.role}</small></div><button className="icon-button logout-button" title="Sign out" aria-label="Sign out" onClick={() => setSession(null)}><LogOut size={17} /></button></div>
        </div>
      </aside>

      <main className="main-content" id="overview">
        <header className="topbar"><div className="breadcrumb">Network operations <span>/</span> <b>Overview</b></div><div className="topbar-right"><span className="live-indicator"><i /> LIVE INVENTORY</span><button className="help-button" title="API health status" aria-label="API health status"><CircleHelp size={17} /></button></div></header>
        <div className="page-content">
          <section className="page-heading" data-nav-section="overview"><div><p className="eyebrow">MONITORING / DEVICE FLEET</p><h1>Network overview</h1><p className="subtitle">A current read on your connected infrastructure.</p></div><div className="heading-actions"><span className={`role-chip ${isAdmin ? 'admin' : ''}`}><ShieldCheck size={14} /> {session.profile.role}</span>{isAdmin && <button className="primary-button" onClick={() => setModalOpen(true)}><Plus size={17} /> Add device</button>}</div></section>

          {error && <div className="alert-banner" role="alert"><AlertTriangle size={18} /><span>{error}</span><button className="icon-button" onClick={() => setRefresh((value) => value + 1)} aria-label="Retry"><ArrowDownToLine size={16} /></button></div>}
          {notice && <div className="toast" role="status"><Check size={17} />{notice}<button className="icon-button" onClick={() => setNotice('')} aria-label="Dismiss"><X size={15} /></button></div>}

          <section className="metric-grid" aria-label="Full inventory summary">
            <MetricCard label="Total devices" value={summary?.total_devices} icon={<Network size={18} />} accent="mint" loading={busy && !summary} foot="Across all device types" />
            <MetricCard label="Online" value={summary?.online_count} icon={<Activity size={18} />} accent="green" loading={busy && !summary} foot="Reporting as operational" />
            <MetricCard label="Offline" value={summary?.offline_count} icon={<AlertTriangle size={18} />} accent="coral" loading={busy && !summary} foot="Require attention" />
            <div className="metric-card uptime-card"><div className="metric-top"><span>Fleet health</span><span className="metric-icon amber"><Gauge size={18} /></span></div><div className="health-value">{summary?.total_devices ? `${Math.round((summary.online_count / summary.total_devices) * 100)}%` : '—'}</div><div className="health-rail"><span style={{ width: `${summary?.total_devices ? (summary.online_count / summary.total_devices) * 100 : 0}%` }} /></div><div className="metric-foot">Online share of full inventory</div></div>
          </section>

          <section className="analytics-grid" id="analytics" data-nav-section="analytics">
            <div className="panel distribution-panel"><div className="panel-heading"><div><p className="eyebrow">FLEET COMPOSITION</p><h2>Device distribution</h2></div><span className="panel-kicker">BY TYPE</span></div>
              {!analytics?.devices_by_type.length ? <div className="compact-empty">No device data yet</div> : <div className="distribution-list">{analytics.devices_by_type.map((item) => <div className="distribution-row" key={item.device_type}><div className="distribution-title"><span>{deviceLabels[item.device_type]}</span><b>{item.count}</b></div><div className="stacked-bar"><span className="bar-online" style={{ width: `${item.count ? (item.online / item.count) * 100 : 0}%` }} /><span className="bar-offline" style={{ width: `${item.count ? (item.offline / item.count) * 100 : 0}%` }} /></div><div className="distribution-meta"><span><i className="legend-dot online" />{item.online} online</span><span><i className="legend-dot offline" />{item.offline} offline</span></div></div>)}</div>}
            </div>
            <div className="panel alert-panel"><div className="panel-heading"><div><p className="eyebrow">EVENT STREAM</p><h2>Alert activity</h2></div><span className="alert-total"><AlertTriangle size={15} />{analytics?.total_alerts ?? 0}</span></div>
              <div className="alert-summary"><div><strong>{analytics?.total_alerts ?? '—'}</strong><span>Total alerts</span></div><div><strong>{analytics?.repeated_alert_devices.length ?? '—'}</strong><span>Repeat devices</span></div></div>
              {analytics?.latest_alerts.length ? <div className="latest-alerts">{analytics.latest_alerts.slice(0, 2).map((alert) => <div className="latest-alert" key={alert.id}><span className="alert-mark"><AlertTriangle size={14} /></span><span className="latest-alert-copy"><b>{alert.name}</b><small>{alert.message}</small></span><time>{new Date(alert.timestamp).toLocaleDateString()}</time></div>)}</div> : <div className="compact-empty">No alert events recorded</div>}
            </div>
          </section>

          <section className="panel inventory-panel" id="inventory" data-nav-section="inventory">
            <div className="inventory-heading"><div><p className="eyebrow">ASSETS / LIVE RECORDS</p><h2>Device inventory</h2></div><span className="result-count">{busy ? 'Loading…' : `${devices.length} ${devices.length === 1 ? 'result' : 'results'}`}</span></div>
            <div className="filter-bar"><label className="search-box"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name, ID, or IP address" aria-label="Search devices" /></label><label className="select-wrap"><span>Status</span><select value={status} onChange={(event) => setStatus(event.target.value)} aria-label="Filter by status"><option value="all">All statuses</option><option value="online">Online</option><option value="offline">Offline</option></select><ChevronDown size={14} /></label><label className="select-wrap type-filter"><span>Type</span><select value={deviceType} onChange={(event) => setDeviceType(event.target.value)} aria-label="Filter by device type"><option value="all">All types</option><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select><ChevronDown size={14} /></label><button className="clear-button" onClick={clearFilters} title="Clear search and filters"><FilterX size={16} /><span>Clear</span></button></div>
            <div className="table-scroll"><table><thead><tr><th>DEVICE</th><th>TYPE</th><th>IP ADDRESS</th><th>STATUS</th>{isAdmin && <th className="action-heading">ACTION</th>}</tr></thead><tbody>
              {busy && !devices.length ? <tr><td colSpan={isAdmin ? 5 : 4} className="table-state"><span className="spinner" /> Loading inventory</td></tr> : devices.map((device) => <tr key={device.device_id}><td><div className="device-name"><span className={`device-glyph ${device.device_type}`}><DeviceIcon type={device.device_type} /></span><span><b>{device.name}</b><small>{device.device_id}</small></span></div></td><td><span className="type-label">{deviceLabels[device.device_type]}</span></td><td className="ip-cell">{device.ip_address}</td><td><span className={`status-pill ${device.status}`}><i />{device.status}</span></td>{isAdmin && <td className="action-cell"><select aria-label={`Set ${device.device_id} status`} value={device.status} onChange={(event) => changeStatus(device, event.target.value as DeviceStatus)}><option value="online">Online</option><option value="offline">Offline</option></select></td>}</tr>)}
              {!busy && devices.length === 0 && <tr><td colSpan={isAdmin ? 5 : 4} className="empty-state"><div className="empty-icon"><Search size={20} /></div><b>No devices match</b><span>Try a different search or clear the selected filters.</span><button className="text-button" onClick={clearFilters}>Clear filters</button></td></tr>}
            </tbody></table></div>
            <div className="table-foot"><span>Sorted by device ID</span><span><i className="foot-live" />Inventory synced</span></div>
          </section>
          <footer className="page-footer"><span>NETPULSE / NETWORK OPERATIONS</span><span>READ-ONLY MONITORING · {new Date().getFullYear()}</span></footer>
        </div>
      </main>
      {modalOpen && <AddDeviceModal onClose={() => setModalOpen(false)} onSubmit={addDevice} />}
    </div>
  )
}

function MetricCard({ label, value, icon, accent, loading, foot }: { label: string; value?: number; icon: React.ReactNode; accent: string; loading: boolean; foot: string }) {
  return <div className="metric-card"><div className="metric-top"><span>{label}</span><span className={`metric-icon ${accent}`}>{icon}</span></div><div className="metric-value">{loading ? <span className="value-skeleton" /> : value ?? 0}</div><div className="metric-foot">{foot}</div></div>
}

function DeviceIcon({ type }: { type: DeviceType }) {
  if (type === 'server') return <Server size={16} />
  if (type === 'switch') return <Cpu size={16} />
  return <Network size={16} />
}

function AddDeviceModal({ onClose, onSubmit }: { onClose: () => void; onSubmit: (form: DeviceForm) => Promise<void> }) {
  const [form, setForm] = useState<DeviceForm>(emptyForm)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onSubmit(form)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to register device')
    } finally {
      setBusy(false)
    }
  }

  return <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title"><header className="modal-heading"><div><p className="eyebrow">ASSET REGISTRATION</p><h2 id="modal-title">Add a device</h2></div><button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={19} /></button></header><form onSubmit={submit} className="device-form"><label>Device ID<input required maxLength={64} pattern="[A-Za-z0-9_-]+" value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} placeholder="RTR-106" /></label><label>Device name<input required maxLength={100} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Chennai Edge Router" /></label><div className="form-row"><label>Device type<select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceType })}><option value="router">Router</option><option value="switch">Switch</option><option value="server">Server</option></select></label><label>Initial status<select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceStatus })}><option value="online">Online</option><option value="offline">Offline</option></select></label></div><label>IPv4 address<input required type="text" inputMode="decimal" pattern="(?:[0-9]{1,3}\.){3}[0-9]{1,3}" value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} placeholder="192.168.80.10" /></label>{error && <p className="form-error" role="alert">{error}</p>}<div className="modal-actions"><button type="button" className="secondary-button" onClick={onClose}>Cancel</button><button className="primary-button" disabled={busy}>{busy ? 'Registering…' : 'Register device'} <ArrowUpRight size={16} /></button></div></form></section></div>
}

export default App