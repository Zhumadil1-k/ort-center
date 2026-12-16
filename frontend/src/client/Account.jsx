import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Card, useApi, useToast } from '../ui.jsx'
import { useSession } from './session.jsx'

const EMPTY = { fullName: '', birthDate: '', gender: 'M', phone: '+996 ', email: '', school: '', grade: 11, cityId: 1, targetScore: 180 }

/** Вход по телефону и регистрация абитуриента. */
export default function Account() {
  const [tab, setTab] = useState('login')
  return <div className="account">
    <div className="tabs">
      <button className={tab === 'login' ? 'on' : ''} onClick={() => setTab('login')}>Вход</button>
      <button className={tab === 'register' ? 'on' : ''} onClick={() => setTab('register')}>Регистрация</button>
    </div>
    {tab === 'login' ? <Login /> : <Register />}
  </div>
}

function useEnter() {
  const { login } = useSession()
  const navigate = useNavigate()
  return (s) => { login(s); navigate('/cabinet') }
}

function Login() {
  const [phone, setPhone] = useState('+996 ')
  const [err, setErr] = useState(null)
  const enter = useEnter()
  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    try { enter(await api.post('/client/login', { phone })) } catch (ex) { setErr(ex) }
  }
  return <Card title="Вход в личный кабинет" sub="Введите номер телефона, указанный при регистрации">
    {err && <div className="alert">{err.message}</div>}
    <form className="form" onSubmit={submit}>
      <label className="full">Телефон<input value={phone} onChange={(e) => setPhone(e.target.value)} required autoFocus /></label>
      <div className="form-actions full"><button className="btn primary">Войти</button></div>
    </form>
    <p className="small muted">Для демонстрации можно войти телефоном любого абитуриента из админ-панели.</p>
  </Card>
}

function Register() {
  const [f, setF] = useState(EMPTY)
  const [err, setErr] = useState(null)
  const lookups = useApi('/lookups')
  const enter = useEnter()
  const toast = useToast()
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    try {
      const s = await api.post('/client/register', { ...f, grade: Number(f.grade), targetScore: Number(f.targetScore), cityId: f.cityId ? Number(f.cityId) : null })
      toast('Добро пожаловать, ' + s.shortName + '!')
      enter(s)
    } catch (ex) { setErr(ex) }
  }
  const fe = (k) => err?.fields?.[k] && <span className="field-error">{err.fields[k]}</span>
  return <Card title="Регистрация абитуриента" sub="После регистрации можно записаться в группу и оплатить курс онлайн">
    {err && <div className="alert">{err.message}</div>}
    <form className="form" onSubmit={submit}>
      <label className="full">ФИО<input value={f.fullName} onChange={set('fullName')} required maxLength={100} placeholder="Фамилия Имя" />{fe('fullName')}</label>
      <label>Дата рождения<input type="date" value={f.birthDate} onChange={set('birthDate')} required />{fe('birthDate')}</label>
      <label>Пол<select value={f.gender} onChange={set('gender')}><option value="M">мужской</option><option value="F">женский</option></select></label>
      <label>Телефон<input value={f.phone} onChange={set('phone')} required />{fe('phone')}</label>
      <label>E-mail<input type="email" value={f.email} onChange={set('email')} />{fe('email')}</label>
      <label className="full">Школа<input value={f.school} onChange={set('school')} required placeholder="СШ №61" />{fe('school')}</label>
      <label>Класс<select value={f.grade} onChange={set('grade')}><option value={10}>10</option><option value={11}>11</option><option value={12}>выпускник</option></select></label>
      <label>Город<select value={f.cityId} onChange={set('cityId')}>
        <option value="">—</option>{lookups.data?.cities.map((c) => <option key={c.cityId} value={c.cityId}>{c.name}</option>)}
      </select></label>
      <label>Цель: балл ОРТ (110–245)<input type="number" min={110} max={245} value={f.targetScore} onChange={set('targetScore')} />{fe('targetScore')}</label>
      <div className="form-actions full"><button className="btn primary">Зарегистрироваться</button></div>
    </form>
  </Card>
}
