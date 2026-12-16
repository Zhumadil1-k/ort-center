import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { qs } from '../api.js'
import { Card, Empty, fmtDate, fmtMoney, fmtNum, Loader, Pager, useApi } from '../ui.jsx'
import StudentForm from './StudentForm.jsx'

export default function Students() {
  const [params] = useSearchParams()
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const [grade, setGrade] = useState('')
  const [city, setCity] = useState('')
  const [sort, setSort] = useState(params.get('sort') || 'name')
  const [page, setPage] = useState(0)
  const [creating, setCreating] = useState(false)
  const navigate = useNavigate()
  const lookups = useApi('/lookups')

  // поиск с задержкой 300 мс, чтобы не дёргать API на каждую букву
  useEffect(() => {
    const t = setTimeout(() => { setQuery(q); setPage(0) }, 300)
    return () => clearTimeout(t)
  }, [q])

  const list = useApi('/students' + qs({ q: query, grade, city, sort, page, size: 20 }))

  return <>
    <div className="page-head">
      <div><h1>Абитуриенты</h1><div className="page-sub">Поиск по ФИО, телефону или школе · данные из представления v_student_overview</div></div>
      <button className="btn primary" onClick={() => setCreating(true)}>+ Новый абитуриент</button>
    </div>
    <Card>
      <div className="toolbar">
        <input className="search" placeholder="Поиск: ФИО, телефон, школа" value={q} onChange={(e) => setQ(e.target.value)} />
        <select value={grade} onChange={(e) => { setGrade(e.target.value); setPage(0) }} aria-label="Класс">
          <option value="">Все классы</option><option value="10">10 класс</option>
          <option value="11">11 класс</option><option value="12">Выпускник</option>
        </select>
        <select value={city} onChange={(e) => { setCity(e.target.value); setPage(0) }} aria-label="Город">
          <option value="">Все города</option>
          {lookups.data?.cities.map((c) => <option key={c.cityId} value={c.name}>{c.name}</option>)}
        </select>
        <div className="seg" role="group" aria-label="Сортировка">
          {[['name', 'По имени'], ['new', 'Новые'], ['paid', 'По оплатам'], ['ort', 'По баллу ОРТ']].map(([k, l]) =>
            <button key={k} className={sort === k ? 'on' : ''} onClick={() => { setSort(k); setPage(0) }}>{l}</button>)}
        </div>
      </div>
      <Loader state={list}>{(d) => d.items.length === 0 ? <Empty>Никого не найдено</Empty> : <>
        <div className="table-wrap"><table>
          <thead><tr>
            <th>ФИО</th><th>Класс</th><th>Город</th><th>Школа</th><th>Филиалы</th>
            <th className="num">Курсов</th><th className="num">Оплачено</th><th className="num">Цель</th><th className="num">ОРТ</th><th>Регистрация</th>
          </tr></thead>
          <tbody>{d.items.map((s) => <tr key={s.studentId} className="clickable" onClick={() => navigate(`/admin/students/${s.studentId}`)}>
            <td><Link to={`/admin/students/${s.studentId}`} onClick={(e) => e.stopPropagation()}>{s.fullName}</Link><div className="small muted">{s.phone}</div></td>
            <td>{s.grade === 12 ? 'выпускник' : s.grade}</td>
            <td>{s.city ?? '—'}</td>
            <td className="muted">{s.school}</td>
            <td className="muted small wrap" style={{ maxWidth: 220 }}>{s.branches ?? '—'}</td>
            <td className="num">{s.coursesActive > 0 ? <b>{s.coursesActive}</b> : 0}<span className="muted"> / {s.coursesTotal}</span></td>
            <td className="num">{fmtMoney(s.totalPaid)}</td>
            <td className="num">{s.targetScore}</td>
            <td className="num">{s.ortScore ? <b>{s.ortScore}</b> : <span className="muted">—</span>}</td>
            <td className="muted">{fmtDate(s.registeredAt)}</td>
          </tr>)}</tbody>
        </table></div>
        <Pager page={d.page} pages={Math.ceil(d.total / d.size)} total={d.total} onPage={setPage} />
      </>}</Loader>
    </Card>
    {creating && <StudentForm cities={lookups.data?.cities || []} onClose={() => setCreating(false)}
      onSaved={(s) => { setCreating(false); navigate(`/admin/students/${s.studentId}`) }} />}
    <div className="small muted" style={{ marginTop: 8 }}>Показано по 20 записей · всего в базе {fmtNum(list.data?.total)}</div>
  </>
}
