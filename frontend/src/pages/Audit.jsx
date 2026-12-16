import { useState } from 'react'
import { api, qs } from '../api.js'
import { Badge, Card, Empty, fmtDateTime, Loader, useApi, useToast } from '../ui.jsx'

/** Показывает только изменившиеся поля между old_data и new_data. */
function Diff({ oldData, newData }) {
  const o = oldData ? JSON.parse(oldData) : null
  const n = newData ? JSON.parse(newData) : null
  if (o && n) {
    const keys = Object.keys(n).filter((k) => JSON.stringify(o[k]) !== JSON.stringify(n[k]) && k !== 'updated_at')
    if (keys.length === 0) return <span className="muted small">без изменений значений</span>
    return <div className="small">{keys.map((k) => <div key={k}>
      <span className="muted">{k}:</span> <s className="muted">{String(o[k])}</s> → <b>{String(n[k])}</b>
    </div>)}</div>
  }
  return <pre className="json">{JSON.stringify(o || n)}</pre>
}

export default function Audit() {
  const [table, setTable] = useState('')
  const log = useApi('/audit' + qs({ table, limit: 150 }))
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  const refresh = async () => {
    setBusy(true)
    try {
      const r = await api.post('/reports/refresh-stats')
      toast(`${r.message}: ${r.rows} строк в branch_monthly_stats`)
    } catch (e) { toast(e.message, 'error') } finally { setBusy(false) }
  }

  return <>
    <div className="page-head">
      <div><h1>Журнал аудита</h1><div className="page-sub">Таблица audit_log заполняется триггером trg_audit при INSERT / UPDATE / DELETE</div></div>
      <button className="btn" onClick={refresh} disabled={busy}>{busy ? 'Пересчёт…' : '↻ Пересчитать итоги филиалов (процедура)'}</button>
    </div>
    <Card>
      <div className="toolbar">
        <div className="seg">{[['', 'Все'], ['payments', 'Оплаты'], ['enrollments', 'Записи'], ['students', 'Ученики']].map(([k, l]) =>
          <button key={k} className={table === k ? 'on' : ''} onClick={() => setTable(k)}>{l}</button>)}</div>
        <button className="btn sm" onClick={log.reload}>Обновить</button>
      </div>
      <Loader state={log}>{(rows) => rows.length === 0 ? <Empty>Журнал пуст — измените данные, и записи появятся здесь</Empty> :
        <div className="table-wrap"><table>
          <thead><tr><th>№</th><th>Время</th><th>Таблица</th><th>Операция</th><th>ID записи</th><th>Изменения</th><th>Пользователь</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.auditId}>
            <td className="muted">{r.auditId}</td>
            <td>{fmtDateTime(r.changedAt)}</td>
            <td>{r.tableName}</td>
            <td><Badge value={r.operation} /></td>
            <td className="num">{r.recordId}</td>
            <td className="wrap"><Diff oldData={r.oldData} newData={r.newData} /></td>
            <td className="muted">{r.changedBy}</td>
          </tr>)}</tbody>
        </table></div>}</Loader>
    </Card>
  </>
}
