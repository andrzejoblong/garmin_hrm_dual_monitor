import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import type { Sample } from '../api/client'

interface HRChartProps {
  samples: Sample[]
}

export function HRChart({ samples }: HRChartProps) {
  const data = samples.map((s) => ({
    time: new Date(s.timestamp).toLocaleTimeString(),
    hr: s.heart_rate,
  }))

  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={data}>
        <XAxis dataKey="time" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
        <YAxis domain={['auto', 'auto']} />
        <Tooltip />
        <Line type="monotone" dataKey="hr" stroke="#e74c3c" dot={false} strokeWidth={2} />
      </LineChart>
    </ResponsiveContainer>
  )
}
