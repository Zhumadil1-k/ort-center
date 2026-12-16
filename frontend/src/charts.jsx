// Графики (Recharts). Правила: одна ось Y, тонкие столбцы со скруглённым верхом,
// линия 2px, приглушённая сетка, подсказка при наведении, легенда при 2+ рядах.
import {
  Bar, BarChart, CartesianGrid, ComposedChart, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { fmtShortMoney, useChartColors } from './ui.jsx'

function Tip({ active, payload, label, labelFmt, rows }) {
  if (!active || !payload?.length) return null
  const p = payload[0].payload
  return <div className="chart-tip">
    <b>{labelFmt ? labelFmt(label, p) : label}</b>
    {rows.map((r) => <div key={r.key}>{r.name}: <span>{r.fmt ? r.fmt(p[r.key], p) : p[r.key] ?? '—'}</span></div>)}
  </div>
}

const axisProps = (c) => ({
  tick: { fill: c.ink2, fontSize: 11 }, tickLine: false, axisLine: { stroke: c.axis },
})

/** Столбцы (одна серия) + необязательная линия того же масштаба. */
export function BarLineChart({ data, x, bar, line, height = 260, xFmt, yFmt = fmtShortMoney, tipRows, labelFmt, barName, lineName }) {
  const c = useChartColors()
  if (!c) return null
  return <>
    {line && <div className="legend" style={{ marginBottom: 6 }}>
      <span><i style={{ background: c.s1 }} />{barName}</span>
      <span><i className="line" style={{ background: c.s2 }} />{lineName}</span>
    </div>}
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} barCategoryGap="28%">
        <CartesianGrid vertical={false} stroke={c.grid} />
        <XAxis dataKey={x} {...axisProps(c)} tickFormatter={xFmt} interval="preserveStartEnd" minTickGap={12} />
        <YAxis {...axisProps(c)} axisLine={false} tickFormatter={yFmt} width={56} />
        <Tooltip cursor={{ fill: c.grid, opacity: 0.5 }}
          content={<Tip rows={tipRows} labelFmt={labelFmt} />} />
        <Bar isAnimationActive={false} dataKey={bar} fill={c.s1} radius={[4, 4, 0, 0]} maxBarSize={28} />
        {line && <Line isAnimationActive={false} dataKey={line} stroke={c.s2} strokeWidth={2} dot={false} activeDot={{ r: 5, stroke: c.surface, strokeWidth: 2 }} />}
      </ComposedChart>
    </ResponsiveContainer>
  </>
}

/** Горизонтальные столбцы (категории по вертикали). */
export function HBarChart({ data, y, value, height, xFmt = (v) => v, tipRows, yWidth = 170 }) {
  const c = useChartColors()
  if (!c) return null
  const h = height || Math.max(160, data.length * 30 + 30)
  return <ResponsiveContainer width="100%" height={h}>
    <BarChart data={data} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }} barCategoryGap="30%">
      <CartesianGrid horizontal={false} stroke={c.grid} />
      <XAxis type="number" {...axisProps(c)} tickFormatter={xFmt} />
      <YAxis type="category" dataKey={y} {...axisProps(c)} axisLine={false} width={yWidth}
        tick={{ fill: c.ink, fontSize: 12 }} />
      <Tooltip cursor={{ fill: c.grid, opacity: 0.5 }} content={<Tip rows={tipRows} />} />
      <Bar isAnimationActive={false} dataKey={value} fill={c.s1} radius={[0, 4, 4, 0]} maxBarSize={18} />
    </BarChart>
  </ResponsiveContainer>
}

/** Линия одной серии с точками (прогресс ученика). */
export function SimpleLine({ data, x, y, height = 220, xFmt, yFmt, tipRows, domain }) {
  const c = useChartColors()
  if (!c) return null
  return <ResponsiveContainer width="100%" height={height}>
    <LineChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
      <CartesianGrid vertical={false} stroke={c.grid} />
      <XAxis dataKey={x} {...axisProps(c)} tickFormatter={xFmt} />
      <YAxis {...axisProps(c)} axisLine={false} tickFormatter={yFmt} width={44} domain={domain} />
      <Tooltip content={<Tip rows={tipRows} labelFmt={xFmt} />} />
      <Line isAnimationActive={false} dataKey={y} stroke={c.s1} strokeWidth={2}
        dot={{ r: 4, fill: c.s1, stroke: c.surface, strokeWidth: 2 }}
        activeDot={{ r: 6, stroke: c.surface, strokeWidth: 2 }} />
    </LineChart>
  </ResponsiveContainer>
}
