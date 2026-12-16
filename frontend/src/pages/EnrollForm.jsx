import { useEffect, useState } from 'react'
import { api, qs } from '../api.js'
import { fmtDate, fmtMoney, LEVEL, METHOD, Modal, useApi, useToast } from '../ui.jsx'

/**
 * Запись на курс (процедура sp_enroll_student).
 * Можно открыть из карточки ученика (studentId задан) или из группы (groupId задан).
 * Перед отправкой показывается результат проверки бизнес-правила fn_check_enrollment.
 */
export default function EnrollForm({ studentId, studentName, groupId, onClose, onDone }) {
  const groups = useApi('/groups?' + 'status=')
  const lookups = useApi('/lookups')
  const [student, setStudent] = useState(studentId ? { studentId, fullName: studentName } : null)
  const [search, setSearch] = useState('')
  const [found, setFound] = useState([])
  const [gid, setGid] = useState(groupId || '')
  const [discount, setDiscount] = useState(0)
  const [first, setFirst] = useState(0)
  const [method, setMethod] = useState('mbank')
  const [operator, setOperator] = useState('')
  const [check, setCheck] = useState(null)
  const [err, setErr] = useState(null)
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const open = (groups.data || []).filter((g) => g.status === 'planned' || g.status === 'active')
  const group = open.find((g) => g.groupId === Number(gid))
  const price = group ? Math.round(group.price * (100 - discount)) / 100 : 0

  useEffect(() => {
    if (studentId || search.trim().length < 2) { setFound([]); return }
    const t = setTimeout(() => api.get('/students' + qs({ q: search, size: 8 })).then((d) => setFound(d.items)), 250)
    return () => clearTimeout(t)
  }, [search, studentId])

  useEffect(() => {
    setCheck(null)
    if (student && gid) api.get(`/groups/${gid}/check?studentId=${student.studentId}`).then(setCheck)
  }, [student, gid])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setErr(null)
    try {
      const r = await api.post('/enrollments', {
        studentId: student.studentId, groupId: Number(gid), discountPct: Number(discount),
        firstPayment: Number(first), method, operatorId: operator ? Number(operator) : null,
      })
      toast(`${r.student} записан(а) в группу ${r.code}`)
      onDone(r)
    } catch (ex) { setErr(ex) } finally { setBusy(false) }
  }

  return <Modal title="Запись на курс" sub="Выполняется хранимой процедурой sp_enroll_student в одной транзакции" onClose={onClose}>
    {err && <div className="alert">{err.message}</div>}
    <form className="form" onSubmit={submit}>
      <label className="full">Ученик
        {student ? <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <b style={{ color: 'var(--ink)' }}>{student.fullName}</b>
          {!studentId && <button type="button" className="btn sm" onClick={() => setStudent(null)}>сменить</button>}
        </div> : <>
          <input placeholder="Начните вводить ФИО или телефон" value={search} onChange={(e) => setSearch(e.target.value)} autoFocus />
          {found.map((s) => <button type="button" key={s.studentId} className="btn sm" style={{ justifyContent: 'flex-start' }}
            onClick={() => setStudent(s)}>{s.fullName} · {s.phone}</button>)}
        </>}
      </label>
      <label className="full">Группа
        <select value={gid} onChange={(e) => setGid(e.target.value)} required disabled={!!groupId}>
          <option value="">— выберите группу —</option>
          {open.map((g) => <option key={g.groupId} value={g.groupId}>
            {g.code} · {g.course} · {g.branch} · {g.students}/{g.maxStudents} · с {fmtDate(g.startDate)}
          </option>)}
        </select>
      </label>
      {group && <div className="full small muted">
        {group.subject} · {LEVEL[group.level]} · преподаватель {group.teacher ?? '—'} · цена курса {fmtMoney(group.price)}
      </div>}
      {check && <div className={'full alert' + (check.allowed ? ' ok' : '')} style={{ margin: 0 }}>
        Проверка fn_check_enrollment: {check.allowed ? 'запись разрешена' : check.message}
      </div>}
      <label>Скидка, % (0–50)<input type="number" min={0} max={50} value={discount} onChange={(e) => setDiscount(e.target.value)} /></label>
      <label>К оплате<input value={fmtMoney(price)} readOnly /></label>
      <label>Первый платёж<input type="number" min={0} value={first} onChange={(e) => setFirst(e.target.value)} /></label>
      <label>Способ оплаты<select value={method} onChange={(e) => setMethod(e.target.value)}>
        {Object.entries(METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
      <label className="full">Принял оплату<select value={operator} onChange={(e) => setOperator(e.target.value)}>
        <option value="">—</option>
        {lookups.data?.operators.filter((o) => !group || o.branchId === group.branchId).map((o) =>
          <option key={o.employeeId} value={o.employeeId}>{o.fullName}</option>)}
      </select></label>
      <div className="form-actions full">
        <button type="button" className="btn" onClick={onClose}>Отмена</button>
        <button className="btn primary" disabled={busy || !student || !gid || (check && !check.allowed)}>
          {busy ? 'Запись…' : 'Записать'}
        </button>
      </div>
    </form>
  </Modal>
}
