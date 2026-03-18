interface StatCardProps {
  label: string
  value: string | number | null
  unit?: string
}

export function StatCard({ label, value, unit }: StatCardProps) {
  return (
    <div style={{ border: '1px solid #ddd', borderRadius: 8, padding: '12px 16px', minWidth: 120 }}>
      <div style={{ fontSize: 12, color: '#888' }}>{label}</div>
      <div style={{ fontSize: 24, fontWeight: 'bold' }}>
        {value ?? '—'}
        {unit && <span style={{ fontSize: 14, marginLeft: 4 }}>{unit}</span>}
      </div>
    </div>
  )
}
