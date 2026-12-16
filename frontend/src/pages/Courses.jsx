import { useState } from 'react'
import { api } from '../api.js'
import { Card, Loader, Modal, fmtMoney, useApi, useToast } from '../ui.jsx'

const EMPTY = { subjectId: 1, title: '', level: 'basic', durationWeeks: 12, price: 12000, active: true }

/** Админ-панель: курсы (CRUD через /api/courses). Активные курсы видны клиентам в каталоге. */
export default function Courses() {
  const state = useApi('/courses')
  const lookups = useApi('/lookups')
  const [edit, setEdit] = useState(null)
  const toast = useToast()

  const remove = async (c) => {
    if (!confirm(`Удалить курс «${c.title}»?`)) return
    try { await api.del(`/courses/${c.id}`); toast('Курс удалён'); state.reload() }
    catch (e) { toast(e.message, 'error') }
  }

  return <>
    <div className="page-head">
      <h1>Курсы</h1>
      <div className="page-sub">Каталог курсов сети · CourseController → CourseService → CourseRepository (JdbcTemplate)</div>
    </div>
    <Card title="Все курсы" right={<button className="btn primary" onClick={() => setEdit(EMPTY)}>+ Новый курс</button>}>
      <Loader state={state}>{(rows) => <div className="table-wrap"><table>
        <thead><tr><th>Курс</th><th>Предмет</th><th>Уровень</th><th>Недель</th><th>Цена</th><th>В каталоге</th><th></th></tr></thead>
        <tbody>{rows.map((c) => <tr key={c.id}>
          <td><b>{c.title}</b></td><td>{c.subject}</td><td>{c.levelTitle}</td><td>{c.durationWeeks}</td>
          <td>{fmtMoney(c.price)}</td>
          <td>{c.active ? <span className="badge good">да</span> : <span className="badge">скрыт</span>}</td>
          <td style={{ whiteSpace: 'nowrap' }}>
            <button className="btn sm" onClick={() => setEdit(c)}>изменить</button>{' '}
            <button className="btn sm danger" onClick={() => remove(c)}>удалить</button>
          </td>
        </tr>)}</tbody>
      </table></div>}</Loader>
    </Card>
    {edit && <CourseForm course={edit} subjects={lookups.data?.subjects || []} onClose={() => setEdit(null)}
      onSaved={() => { setEdit(null); state.reload() }} />}
  </>
}

function CourseForm({ course, subjects, onClose, onSaved }) {
  const [f, setF] = useState({ ...EMPTY, ...course })
  const [err, setErr] = useState(null)
  const toast = useToast()
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    const body = { subjectId: Number(f.subjectId), title: f.title, level: f.level, durationWeeks: Number(f.durationWeeks), price: Number(f.price), active: f.active }
    try {
      course.id ? await api.put(`/courses/${course.id}`, body) : await api.post('/courses', body)
      toast(course.id ? 'Курс сохранён' : 'Курс добавлен')
      onSaved()
    } catch (ex) { setErr(ex) }
  }
  const fe = (k) => err?.fields?.[k] && <span className="field-error">{err.fields[k]}</span>
  return <Modal title={course.id ? 'Изменить курс' : 'Новый курс'} onClose={onClose}>
    {err && <div className="alert">{err.message}</div>}
    <form className="form" onSubmit={submit}>
      <label className="full">Название<input value={f.title} onChange={set('title')} required maxLength={120} />{fe('title')}</label>
      <label>Предмет<select value={f.subjectId} onChange={set('subjectId')}>
        {subjects.map((s) => <option key={s.subjectId} value={s.subjectId}>{s.name}</option>)}</select></label>
      <label>Уровень<select value={f.level} onChange={set('level')}>
        <option value="basic">Базовый</option><option value="intensive">Интенсив</option><option value="premium">Премиум</option></select></label>
      <label>Длительность, недель<input type="number" min={1} max={52} value={f.durationWeeks} onChange={set('durationWeeks')} />{fe('durationWeeks')}</label>
      <label>Цена, сом<input type="number" min={0} step="100" value={f.price} onChange={set('price')} />{fe('price')}</label>
      <label className="full check"><input type="checkbox" checked={f.active} onChange={set('active')} /> показывать в каталоге для клиентов</label>
      <div className="form-actions full">
        <button type="button" className="btn" onClick={onClose}>Отмена</button>
        <button className="btn primary">Сохранить</button>
      </div>
    </form>
  </Modal>
}
