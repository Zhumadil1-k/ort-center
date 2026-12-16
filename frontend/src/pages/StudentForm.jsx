import { useState } from 'react'
import { api } from '../api.js'
import { Modal, useToast } from '../ui.jsx'

const EMPTY = { fullName: '', birthDate: '', gender: 'M', phone: '+996 ', email: '', school: '', grade: 11, cityId: 1, targetScore: 180 }

/** Форма создания / редактирования абитуриента. Ошибки валидации сервера показываются у полей. */
export default function StudentForm({ student, cities, onClose, onSaved }) {
  const [f, setF] = useState(student ? {
    fullName: student.fullName, birthDate: String(student.birthDate).slice(0, 10), gender: student.gender,
    phone: student.phone, email: student.email || '', school: student.school, grade: student.grade,
    cityId: student.cityId ?? '', targetScore: student.targetScore,
  } : EMPTY)
  const [err, setErr] = useState(null)
  const [saving, setSaving] = useState(false)
  const toast = useToast()
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setSaving(true)
    setErr(null)
    const body = { ...f, grade: Number(f.grade), targetScore: Number(f.targetScore), cityId: f.cityId ? Number(f.cityId) : null }
    try {
      const saved = student ? await api.put(`/students/${student.studentId}`, body) : await api.post('/students', body)
      toast(student ? 'Данные сохранены' : 'Абитуриент добавлен')
      onSaved(saved)
    } catch (ex) {
      setErr(ex)
    } finally {
      setSaving(false)
    }
  }
  const fe = (k) => err?.fields?.[k] && <span className="field-error">{err.fields[k]}</span>

  return <Modal title={student ? 'Редактирование' : 'Новый абитуриент'} onClose={onClose}>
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
        <option value="">—</option>{cities.map((c) => <option key={c.cityId} value={c.cityId}>{c.name}</option>)}
      </select></label>
      <label>Целевой балл ОРТ (110–245)<input type="number" min={110} max={245} value={f.targetScore} onChange={set('targetScore')} />{fe('targetScore')}</label>
      <div className="form-actions full">
        <button type="button" className="btn" onClick={onClose}>Отмена</button>
        <button className="btn primary" disabled={saving}>{saving ? 'Сохранение…' : 'Сохранить'}</button>
      </div>
    </form>
  </Modal>
}
