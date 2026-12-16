import { useState } from 'react'
import { api } from '../api.js'
import { fmtMoney, METHOD, Modal, useToast } from '../ui.jsx'

/** Новая оплата по записи на курс. */
export default function PaymentForm({ enrollment, title, onClose, onDone }) {
  const rest = Math.max(0, Number(enrollment.finalPrice || 0) - Number(enrollment.paid || 0))
  const [f, setF] = useState({ amount: rest || '', method: 'cash', status: 'paid', note: '' })
  const [err, setErr] = useState(null)
  const toast = useToast()
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    try {
      await api.post('/payments', { enrollmentId: enrollment.enrollmentId, amount: Number(f.amount), method: f.method, status: f.status, note: f.note || null })
      toast('Оплата добавлена')
      onDone()
    } catch (ex) { setErr(ex) }
  }

  return <Modal title={title} sub={`Стоимость ${fmtMoney(enrollment.finalPrice)} · оплачено ${fmtMoney(enrollment.paid)} · остаток ${fmtMoney(rest)}`} onClose={onClose}>
    {err && <div className="alert">{err.message}{err.fields && ': ' + Object.values(err.fields).join(', ')}</div>}
    <form className="form" onSubmit={submit}>
      <label>Сумма, сом<input type="number" step="0.01" value={f.amount} onChange={set('amount')} required /></label>
      <label>Способ<select value={f.method} onChange={set('method')}>
        {Object.entries(METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
      <label>Статус<select value={f.status} onChange={set('status')}>
        <option value="paid">оплачено</option><option value="pending">ожидает подтверждения</option>
      </select></label>
      <label>Примечание<input value={f.note} onChange={set('note')} maxLength={200} /></label>
      <div className="form-actions full">
        <button type="button" className="btn" onClick={onClose}>Отмена</button>
        <button className="btn primary">Добавить оплату</button>
      </div>
    </form>
  </Modal>
}
