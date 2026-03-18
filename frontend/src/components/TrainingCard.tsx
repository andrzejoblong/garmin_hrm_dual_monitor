import type { Training } from '../api/client'

interface TrainingCardProps {
  training: Training
  onClick: () => void
}

export function TrainingCard({ training, onClick }: TrainingCardProps) {
  const statusColor = training.status === 'completed' ? '#2ecc71' : '#f39c12'

  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        border: '1px solid #e5e7eb',
        borderRadius: 10,
        background: '#fff',
        padding: 16,
        width: '100%',
        textAlign: 'left',
        cursor: 'pointer',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}
    >
      <div>
        <div style={{ fontSize: 16, fontWeight: 700 }}>{training.name ?? 'Unnamed'}</div>
        <div style={{ fontSize: 13, color: '#6b7280', marginTop: 4 }}>
          {new Date(training.started_at).toLocaleString()}
        </div>
      </div>
      <span
        style={{
          background: `${statusColor}1a`,
          color: statusColor,
          border: `1px solid ${statusColor}66`,
          borderRadius: 999,
          padding: '4px 10px',
          fontSize: 12,
          fontWeight: 700,
          textTransform: 'capitalize',
        }}
      >
        {training.status.replace('_', ' ')}
      </span>
    </button>
  )
}
