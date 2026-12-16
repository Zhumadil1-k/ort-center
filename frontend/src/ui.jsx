import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api } from './api.js'

// ---------- форматирование ----------
const nf = new Intl.NumberFormat('ru-RU')
export const fmtNum = (v) => (v === null || v === undefined ? '—' : nf.format(Number(v)))
export const fmtMoney = (v) => (v === null || v === undefined ? '—' : nf.format(Math.round(Number(v))) + ' сом')
export const fmtShortMoney = (v) => {
  const n = Number(v || 0)
  if (Math.abs(n) >= 1e6) return (n / 1e6).toFixed(1).replace('.', ',') + ' млн'
  if (Math.abs(n) >= 1e3) return Math.round(n / 1e3) + ' тыс'
  return String(Math.round(n))
}
export const fmtDate = (v) => {
  if (!v) return '—'
  const [y, m, d] = String(v).slice(0, 10).split('-')
  return `${d}.${m}.${y}`
}
export const fmtDateTime = (v) => (v ? `${fmtDate(v)} ${String(v).slice(11, 16)}` : '—')
const MONTHS = ['янв', 'фев', 'мар', 'апр', 'май', 'июн', 'июл', 'авг', 'сен', 'окт', 'ноя', 'дек']
export const fmtMonth = (ym) => {
  const [y, m] = String(ym).split('-')
  return `${MONTHS[Number(m) - 1]} ${y.slice(2)}`
}

// ---------- загрузка данных ----------
export function useApi(url, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: null })
  const load = useCallback(() => {
    if (!url) return
    setState((s) => ({ ...s, loading: true, error: null }))
    api.get(url)
      .then((data) => setState({ data, loading: false, error: null }))
      .catch((error) => setState({ data: null, loading: false, error }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps])
  useEffect(() => { load() }, [load])
  return { ...state, reload: load }
}

// ---------- тема ----------
const ThemeCtx = createContext({ theme: 'light', toggle: () => {} })
export function ThemeProvider({ children }) {
  // Тема ставится на <html> сразу (а не в useEffect): эффекты дочерних графиков
  // выполняются раньше эффекта родителя и иначе прочитали бы цвета старой темы.
  const apply = (t) => {
    document.documentElement.dataset.theme = t
    localStorage.setItem('theme', t)
    return t
  }
  // ?theme=light|dark в адресе (нужно для скриншотов отчёта) имеет приоритет
  const urlTheme = new URLSearchParams(window.location.search).get('theme')
  const [theme, setTheme] = useState(() => apply(urlTheme || localStorage.getItem('theme') ||
    (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')))
  const toggle = () => setTheme(apply(theme === 'dark' ? 'light' : 'dark'))
  return <ThemeCtx.Provider value={{ theme, toggle }}>
    {children}
  </ThemeCtx.Provider>
}
export const useTheme = () => useContext(ThemeCtx)

/** Цвета графиков из CSS-переменных текущей темы (SVG-атрибуты не понимают var()). */
export function useChartColors() {
  const { theme } = useTheme()
  const [c, setC] = useState(null)
  useEffect(() => {
    const s = getComputedStyle(document.documentElement)
    const v = (n) => s.getPropertyValue(n).trim()
    setC({
      s1: v('--series-1'), s2: v('--series-2'), s3: v('--series-3'),
      ink: v('--ink'), ink2: v('--ink-2'), grid: v('--line'), axis: v('--axis'), surface: v('--surface'),
    })
  }, [theme])
  return c
}

// ---------- уведомления ----------
const ToastCtx = createContext(() => {})
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback((text, type = 'ok') => {
    const id = Math.random()
    setItems((x) => [...x, { id, text, type }])
    setTimeout(() => setItems((x) => x.filter((t) => t.id !== id)), 4500)
  }, [])
  return <ToastCtx.Provider value={push}>
    {children}
    <div className="toasts" role="status">
      {items.map((t) => <div key={t.id} className={'toast ' + t.type}>{t.text}</div>)}
    </div>
  </ToastCtx.Provider>
}
export const useToast = () => useContext(ToastCtx)

// ---------- компоненты ----------
export const Spinner = () => <div className="spinner" aria-label="Загрузка" />

export function Loader({ state, children }) {
  if (state.loading && !state.data) return <Spinner />
  if (state.error) return <div className="alert">Ошибка: {state.error.message}</div>
  if (!state.data) return null
  return children(state.data)
}

export function Card({ title, sub, right, children, className = '' }) {
  return <section className={'card ' + className}>
    {(title || right) && <div className="card-head">
      <div>{title && <h2>{title}</h2>}{sub && <div className="card-sub">{sub}</div>}</div>
      {right}
    </div>}
    {children}
  </section>
}

export function Stat({ label, value, foot }) {
  return <div className="card">
    <div className="stat-label">{label}</div>
    <div className="stat-value">{value}</div>
    {foot && <div className="stat-foot">{foot}</div>}
  </div>
}

const STATUS = {
  active: ['good', 'активна'], planned: ['info', 'набор'], finished: ['', 'завершена'], cancelled: ['bad', 'отменена'],
  completed: ['', 'окончил'], dropped: ['bad', 'выбыл'],
  paid: ['good', 'оплачено'], pending: ['warn', 'ожидает'], refunded: ['bad', 'возврат'],
  present: ['good', 'был'], late: ['warn', 'опоздал'], absent: ['bad', 'не был'], excused: ['', 'уважит.'],
  INSERT: ['good', 'INSERT'], UPDATE: ['info', 'UPDATE'], DELETE: ['bad', 'DELETE'],
}
export function Badge({ value, label }) {
  const [cls, text] = STATUS[value] || ['', value]
  return <span className={'badge ' + cls}>{label || text}</span>
}

export const METHOD = { cash: 'Наличные', card: 'Карта', transfer: 'Перевод', mbank: 'MBank' }
export const LEVEL = { basic: 'Базовый', intensive: 'Интенсив', premium: 'Премиум' }
export const POSITION = { director: 'Директор', manager: 'Менеджер', methodist: 'Методист', teacher: 'Преподаватель', operator: 'Оператор' }

export function Modal({ title, sub, onClose, children, wide }) {
  useEffect(() => {
    const k = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [onClose])
  return <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
    <div className={'modal' + (wide ? ' wide' : '')} role="dialog" aria-modal="true">
      <div className="modal-head">
        <div><h2>{title}</h2>{sub && <div className="card-sub">{sub}</div>}</div>
        <button className="x" onClick={onClose} aria-label="Закрыть">×</button>
      </div>
      {children}
    </div>
  </div>
}

export function Pager({ page, pages, total, onPage }) {
  return <div className="pager">
    <span>Всего: {fmtNum(total)}</span>
    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
      <button className="btn sm" disabled={page <= 0} onClick={() => onPage(page - 1)}>← Назад</button>
      <span>стр. {page + 1} из {Math.max(pages, 1)}</span>
      <button className="btn sm" disabled={page + 1 >= pages} onClick={() => onPage(page + 1)}>Вперёд →</button>
    </div>
  </div>
}

/** Мини-полоска процента в ячейке таблицы. */
export function BarCell({ value, max = 100, suffix = '%' }) {
  if (value === null || value === undefined) return <span className="muted">—</span>
  const w = Math.max(0, Math.min(100, (Number(value) / max) * 100))
  return <div className="bar-cell">
    <div className="bar-track"><div className="bar-fill" style={{ width: w + '%' }} /></div>
    <span style={{ minWidth: 44, textAlign: 'right' }}>{fmtNum(value)}{suffix}</span>
  </div>
}

export function Empty({ children = 'Нет данных' }) {
  return <div className="empty">{children}</div>
}
