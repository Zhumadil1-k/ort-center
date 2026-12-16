import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api.js'
import { SimpleLine } from '../charts.jsx'
import {
  Badge, BarCell, Card, Empty, fmtDate, fmtDateTime, fmtMoney, Loader, METHOD, Stat, useApi, useToast,
} from '../ui.jsx'
import EnrollForm from './EnrollForm.jsx'
import StudentForm from './StudentForm.jsx'
import PaymentForm from './PaymentForm.jsx'

const REL = { mother: 'мать', father: 'отец', guardian: 'опекун' }

export default function StudentDetail() {
  const { id } = useParams()
  const st = useApi(`/students/${id}`)
  const lookups = useApi('/lookups')
  const [tab, setTab] = useState('courses')
  const [modal, setModal] = useState(null)
  const navigate = useNavigate()
  const toast = useToast()

  const remove = async () => {
    if (!confirm('Удалить абитуриента? Действие необратимо.')) return
    try {
      await api.del(`/students/${id}`)
      toast('Абитуриент удалён')
      navigate('/admin/students')
    } catch (e) { toast(e.message, 'error') }
  }

  return <Loader state={st}>{(s) => {
    const tests = s.mockTests.filter((t) => t.testType === 'main')
      .map((t) => ({ ...t, pct: Math.round((1000 * t.total) / t.maxTotal) / 10 }))
    return <>
      <div className="page-head">
        <div>
          <div className="small"><Link to="/admin/students">← Абитуриенты</Link></div>
          <h1 style={{ marginTop: 6 }}>{s.fullName}</h1>
          <div className="page-sub">{s.grade === 12 ? 'выпускник' : s.grade + ' класс'} · {s.school} · {s.city ?? 'город не указан'}</div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className="btn primary" onClick={() => setModal('enroll')}>Записать на курс</button>
          <button className="btn" onClick={() => setModal('edit')}>Изменить</button>
          <button className="btn danger" onClick={remove}>Удалить</button>
        </div>
      </div>

      <div className="grid g-4">
        <Stat label="Баланс (fn_student_balance)" value={Number(s.balance) > 0 ? fmtMoney(s.balance) : 'Нет долга'}
          foot={Number(s.balance) > 0 ? 'задолженность по курсам' : 'всё оплачено'} />
        <Stat label="Курсов" value={s.enrollments.length} foot={`${s.enrollments.filter((e) => e.status === 'active').length} активных`} />
        <Stat label="Целевой балл ОРТ" value={s.targetScore}
          foot={tests.length ? `последний пробный: ${tests[tests.length - 1].total} из ${tests[tests.length - 1].maxTotal}` : 'пробных тестов нет'} />
        <Stat label="Официальный ОРТ" value={s.ortScore ?? '—'}
          foot={s.ortScore ? `${s.ortYear} · ${s.certificateNo}${s.grantReceived ? ' · грант' : ''}` : 'ещё не сдавал(а)'} />
      </div>

      <div className="grid g-21 mt">
        <Card>
          <div className="tabs" role="tablist">
            {[['courses', 'Курсы'], ['payments', 'Оплаты'], ['tests', 'Пробные тесты'], ['parents', 'Родители']].map(([k, l]) =>
              <button key={k} className={tab === k ? 'on' : ''} onClick={() => setTab(k)}>{l}</button>)}
          </div>
          {tab === 'courses' && (s.enrollments.length === 0 ? <Empty>Нет записей на курсы</Empty> :
            <div className="table-wrap"><table>
              <thead><tr><th>Группа</th><th>Курс</th><th>Филиал</th><th>Статус</th><th className="num">Цена</th><th className="num">Оплачено</th><th>Посещаемость</th><th /></tr></thead>
              <tbody>{s.enrollments.map((e) => <tr key={e.enrollmentId}>
                <td><Link to={`/admin/groups/${e.groupId}`}>{e.code}</Link><div className="small muted">{fmtDate(e.startDate)} – {fmtDate(e.endDate)}</div></td>
                <td className="wrap">{e.course}<div className="small muted">{e.teacher}</div></td>
                <td className="muted">{e.branch}</td>
                <td><Badge value={e.status} /></td>
                <td className="num">{fmtMoney(e.finalPrice)}{e.discountPct > 0 && <div className="small muted">скидка {e.discountPct}%</div>}</td>
                <td className="num">{fmtMoney(e.paid)}</td>
                <td><BarCell value={e.attendancePct} /></td>
                <td><button className="btn sm" onClick={() => setModal({ pay: e })}>+ оплата</button></td>
              </tr>)}</tbody>
            </table></div>)}
          {tab === 'payments' && (s.payments.length === 0 ? <Empty>Оплат нет</Empty> :
            <div className="table-wrap"><table>
              <thead><tr><th>Дата</th><th>Группа</th><th className="num">Сумма</th><th>Способ</th><th>Статус</th><th>Примечание</th></tr></thead>
              <tbody>{s.payments.map((p) => <tr key={p.paymentId}>
                <td>{fmtDateTime(p.paidAt)}</td><td>{p.code}</td><td className="num">{fmtMoney(p.amount)}</td>
                <td>{METHOD[p.method]}</td><td><Badge value={p.status} /></td><td className="muted">{p.note}</td>
              </tr>)}</tbody>
            </table></div>)}
          {tab === 'tests' && (s.mockTests.length === 0 ? <Empty>Пробных тестов нет</Empty> : <>
            {tests.length > 1 && <>
              <h3>Динамика основного теста, % от максимума</h3>
              <SimpleLine data={tests} x="testDate" y="pct" xFmt={fmtDate} yFmt={(v) => v + '%'} domain={[0, 100]}
                tipRows={[{ key: 'pct', name: 'Результат', fmt: (v) => v + '%' }, { key: 'total', name: 'Баллы', fmt: (v, p) => `${v} из ${p.maxTotal}` }]} />
            </>}
            <div className="table-wrap mt"><table>
              <thead><tr><th>Дата</th><th>Тест</th><th className="num">Итого</th><th>По предметам</th></tr></thead>
              <tbody>{s.mockTests.map((t) => <tr key={t.testId}>
                <td>{fmtDate(t.testDate)}</td><td className="wrap">{t.title}</td>
                <td className="num"><b>{t.total}</b> / {t.maxTotal}</td><td className="muted small">{t.details}</td>
              </tr>)}</tbody>
            </table></div>
          </>)}
          {tab === 'parents' && (s.parents.length === 0 ? <Empty>Нет данных о родителях</Empty> :
            <div className="table-wrap"><table>
              <thead><tr><th>ФИО</th><th>Кем приходится</th><th>Телефон</th><th>Род занятий</th></tr></thead>
              <tbody>{s.parents.map((p) => <tr key={p.parentId}>
                <td>{p.fullName} {p.isPrimary && <span className="badge info plain">основной контакт</span>}</td>
                <td>{REL[p.relation]}</td><td>{p.phone}</td><td className="muted">{p.occupation ?? '—'}</td>
              </tr>)}</tbody>
            </table></div>)}
        </Card>
        <Card title="Анкета">
          <dl className="kv">
            <dt>Телефон</dt><dd>{s.phone}</dd>
            <dt>E-mail</dt><dd>{s.email ?? '—'}</dd>
            <dt>Дата рождения</dt><dd>{fmtDate(s.birthDate)}</dd>
            <dt>Пол</dt><dd>{s.gender === 'F' ? 'женский' : 'мужской'}</dd>
            <dt>Школа</dt><dd>{s.school}</dd>
            <dt>Город</dt><dd>{s.city ?? '—'}</dd>
            <dt>Зарегистрирован</dt><dd>{fmtDateTime(s.registeredAt)}</dd>
            <dt>ID</dt><dd>{s.studentId}</dd>
          </dl>
        </Card>
      </div>

      {modal === 'edit' && <StudentForm student={s} cities={lookups.data?.cities || []} onClose={() => setModal(null)}
        onSaved={() => { setModal(null); st.reload() }} />}
      {modal === 'enroll' && <EnrollForm studentId={s.studentId} studentName={s.fullName} onClose={() => setModal(null)}
        onDone={() => { setModal(null); st.reload() }} />}
      {modal?.pay && <PaymentForm enrollment={modal.pay} title={`Оплата: ${modal.pay.code}`} onClose={() => setModal(null)}
        onDone={() => { setModal(null); st.reload() }} />}
    </>
  }}</Loader>
}
