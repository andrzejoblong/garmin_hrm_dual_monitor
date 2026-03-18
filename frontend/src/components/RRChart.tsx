import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import type { Sample } from '../api/client'

interface RRChartProps {
  samples: Sample[]
}

export function RRChart({ samples }: RRChartProps) {
  const data = samples
    .filter((s) => s.rr_avg_ms !== null)
    .map((s) => ({
      time: new Date(s.timestamp).toLocaleTimeString(),
      rr: s.rr_avg_ms,
    }))

  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={data}>
        <XAxis dataKey="time" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
        <YAxis domain={['auto', 'auto']} />
        <Tooltip />
        <Line type="monotone" dataKey="rr" stroke="#3498db" dot={false} strokeWidth={2} />
      </LineChart>
    </ResponsiveContainer>
  )
}
