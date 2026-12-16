import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { qs } from '../api.js'
import { Badge, BarCell, Card, Empty, fmtDate, fmtMoney, LEVEL, Loader, useApi } from '../ui.jsx'
import EnrollForm from './EnrollForm.jsx'

export default function Groups() {
  const [status, setStatus] = useState('active')
  const [branchId, setBranchId] = useState('')
  const [subjectId, setSubjectId] = useState('')
  const [enroll, setEnroll] = useState(false)
  const lookups = useApi('/lookups')
  const groups = useApi('/groups' + qs({ status, branchId, subjectId }))
  const navigate = useNavigate()

  return <>
    <div className="page-head">
      <div><h1>Группы и курсы</h1><div className="page-sub">Учебные группы по филиалам · заполняемость и статус набора</div></div>
      <button className="btn primary" onClick={() => setEnroll(true)}>+ Записать ученика</button>
    </div>
    <Card>
      <div className="toolbar">
        <div className="seg" role="group" aria-label="Статус">
          {[['active', 'Идут'], ['planned', 'Набор'], ['finished', 'Завершены'], ['cancelled', 'Отменены'], ['', 'Все']].map(([k, l]) =>
            <button key={k} className={status === k ? 'on' : ''} onClick={() => setStatus(k)}>{l}</button>)}
        </div>
        <select value={branchId} onChange={(e) => setBranchId(e.target.value)} aria-label="Филиал">
          <option value="">Все филиалы</option>
          {lookups.data?.branches.map((b) => <option key={b.branchId} value={b.branchId}>{b.name}</option>)}
        </select>
        <select value={subjectId} onChange={(e) => setSubjectId(e.target.value)} aria-label="Предмет">
          <option value="">Все предметы</option>
          {lookups.data?.subjects.map((s) => <option key={s.subjectId} value={s.subjectId}>{s.name}</option>)}
        </select>
      </div>
      <Loader state={groups}>{(rows) => rows.length === 0 ? <Empty>Групп не найдено</Empty> :
        <div className="table-wrap"><table>
          <thead><tr>
            <th>Код</th><th>Курс</th><th>Филиал</th><th>Преподаватель</th><th>Период</th><th>Статус</th>
            <th>Заполняемость</th><th className="num">Занятий</th><th className="num">Цена</th>
          </tr></thead>
          <tbody>{rows.map((g) => <tr key={g.groupId} className="clickable" onClick={() => navigate(`/admin/groups/${g.groupId}`)}>
            <td><Link to={`/admin/groups/${g.groupId}`} onClick={(e) => e.stopPropagation()}>{g.code}</Link></td>
            <td className="wrap" style={{ minWidth: 220 }}>{g.course}</td>
            <td className="muted">{g.branch}{g.roomNumber && <div className="small">ауд. {g.roomNumber}</div>}</td>
            <td>{g.teacher ?? <span className="badge warn">не назначен</span>}</td>
            <td className="small">{fmtDate(g.startDate)} –<br />{fmtDate(g.endDate)}</td>
            <td><Badge value={g.status} /></td>
            <td><BarCell value={g.students} max={g.maxStudents} suffix={` / ${g.maxStudents}`} /></td>
            <td className="num">{g.lessons}</td>
            <td className="num">{fmtMoney(g.price)}</td>
          </tr>)}</tbody>
        </table></div>}</Loader>
    </Card>
    {enroll && <EnrollForm onClose={() => setEnroll(false)} onDone={() => { setEnroll(false); groups.reload() }} />}
  </>
}
