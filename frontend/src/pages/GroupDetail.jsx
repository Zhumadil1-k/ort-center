import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { Badge, BarCell, Card, Empty, fmtDate, fmtMoney, LEVEL, Loader, Stat, useApi, useToast } from '../ui.jsx'
import EnrollForm from './EnrollForm.jsx'

export default function GroupDetail() {
  const { id } = useParams()
  const g = useApi(`/groups/${id}`)
  const [tab, setTab] = useState('students')
  const [enroll, setEnroll] = useState(false)
  const toast = useToast()

  const setStatus = async (status, text) => {
    if (status === 'cancelled' && !confirm('Отменить группу? Триггер переведёт всех учеников в «выбыл», ожидающие оплаты — в возврат.')) return
    try {
      await api.patch(`/groups/${id}/status`, { status })
      toast(text)
      g.reload()
    } catch (e) { toast(e.message, 'error') }
  }
  const setEnrollmentStatus = async (eid, status) => {
    try {
      await api.patch(`/enrollments/${eid}/status`, { status })
      toast('Статус записи обновлён')
      g.reload()
    } catch (e) { toast(e.message, 'error') }
  }

  return <Loader state={g}>{(d) => {
    const active = d.students.filter((s) => s.status !== 'dropped')
    const paid = d.students.reduce((a, s) => a + Number(s.paid), 0)
    const open = d.status === 'planned' || d.status === 'active'
    return <>
      <div className="page-head">
        <div>
          <div className="small"><Link to="/admin/groups">← Группы</Link></div>
          <h1 style={{ marginTop: 6 }}>{d.code} <Badge value={d.status} /></h1>
          <div className="page-sub">{d.course} · {LEVEL[d.level]} · {d.branch}{d.roomNumber ? `, ауд. ${d.roomNumber}` : ''} · преподаватель {d.teacher ?? '—'}</div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {open && <button className="btn primary" onClick={() => setEnroll(true)}>+ Записать ученика</button>}
          {d.status === 'planned' && <button className="btn" onClick={() => setStatus('active', 'Группа запущена')}>Запустить</button>}
          {d.status === 'active' && <button className="btn" onClick={() => setStatus('finished', 'Группа завершена')}>Завершить</button>}
          {open && <button className="btn danger" onClick={() => setStatus('cancelled', 'Группа отменена')}>Отменить группу</button>}
        </div>
      </div>
      <div className="grid g-4">
        <Stat label="Учеников" value={`${active.length} / ${d.maxStudents}`} foot={`${d.students.length - active.length} выбыло`} />
        <Stat label="Период" value={`${fmtDate(d.startDate).slice(0, 5)} – ${fmtDate(d.endDate).slice(0, 5)}`} foot={fmtDate(d.endDate).slice(6)} />
        <Stat label="Проведено занятий" value={d.lessons} foot={d.subject} />
        <Stat label="Оплачено по группе" value={fmtMoney(paid)} foot={`цена курса ${fmtMoney(d.price)}`} />
      </div>
      <Card className="mt">
        <div className="tabs">
          <button className={tab === 'students' ? 'on' : ''} onClick={() => setTab('students')}>Ученики ({d.students.length})</button>
          <button className={tab === 'lessons' ? 'on' : ''} onClick={() => setTab('lessons')}>Занятия ({d.lessonsList.length})</button>
        </div>
        {tab === 'students' && (d.students.length === 0 ? <Empty>В группе пока нет учеников</Empty> :
          <div className="table-wrap"><table>
            <thead><tr><th>Ученик</th><th>Записан</th><th>Статус</th><th className="num">К оплате</th><th>Оплачено</th><th>Посещаемость</th><th /></tr></thead>
            <tbody>{d.students.map((s) => <tr key={s.enrollmentId}>
              <td><Link to={`/admin/students/${s.studentId}`}>{s.fullName}</Link><div className="small muted">{s.phone}</div></td>
              <td>{fmtDate(s.enrolledOn)}</td>
              <td><Badge value={s.status} /></td>
              <td className="num">{fmtMoney(s.finalPrice)}{s.discountPct > 0 && <div className="small muted">−{s.discountPct}%</div>}</td>
              <td><BarCell value={Number(s.paid)} max={Number(s.finalPrice) || 1} suffix=" сом" /></td>
              <td><BarCell value={s.attendancePct} /></td>
              <td>{s.status === 'active' && <button className="btn sm danger" onClick={() => setEnrollmentStatus(s.enrollmentId, 'dropped')}>отчислить</button>}</td>
            </tr>)}</tbody>
          </table></div>)}
        {tab === 'lessons' && (d.lessonsList.length === 0 ? <Empty>Занятий ещё не было</Empty> :
          <div className="table-wrap"><table>
            <thead><tr><th>Дата</th><th>Тема</th><th className="num">Мин.</th><th className="num">Были</th><th className="num">Опоздали</th><th className="num">Отсутствовали</th></tr></thead>
            <tbody>{d.lessonsList.map((l) => <tr key={l.lessonId}>
              <td>{fmtDate(l.lessonDate)}</td><td className="wrap">{l.topic}</td><td className="num">{l.durationMin}</td>
              <td className="num">{l.present}</td><td className="num">{l.late}</td><td className="num">{l.absent}</td>
            </tr>)}</tbody>
          </table></div>)}
      </Card>
      {enroll && <EnrollForm groupId={d.groupId} onClose={() => setEnroll(false)} onDone={() => { setEnroll(false); g.reload() }} />}
    </>
  }}</Loader>
}
