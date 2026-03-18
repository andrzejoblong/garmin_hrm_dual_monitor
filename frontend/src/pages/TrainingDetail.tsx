import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import { samplesApi, trainingsApi, type Sample, type Training, type TrainingStats } from '../api/client'
import { HRChart } from '../components/HRChart'
import { RRChart } from '../components/RRChart'
import { StatCard } from '../components/StatCard'

function formatNumber(value: number | null, decimals = 0): string {
  if (value === null) {
    return '—'
  }

  return value.toFixed(decimals)
}

export default function TrainingDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const trainingId = Number(id)

  const [training, setTraining] = useState<Training | null>(null)
  const [stats, setStats] = useState<TrainingStats | null>(null)
  const [samples, setSamples] = useState<Sample[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isEditing, setIsEditing] = useState(false)
  const [editName, setEditName] = useState('')
  const [actionLoading, setActionLoading] = useState(false)

  useEffect(() => {
    if (!Number.isFinite(trainingId)) {
      setError('Invalid training id')
      setLoading(false)
      return
    }

    const fetchTrainingData = async () => {
      try {
        const [trainingResponse, statsResponse, samplesResponse] = await Promise.all([
          trainingsApi.get(trainingId),
          trainingsApi.stats(trainingId),
          samplesApi.list(trainingId),
        ])

        setTraining(trainingResponse.data)
        setStats(statsResponse.data)
        setSamples(samplesResponse.data)
      } catch {
        setError('Failed to load training details')
      } finally {
        setLoading(false)
      }
    }

    void fetchTrainingData()
  }, [trainingId])

  const rrSamples = useMemo(() => samples.filter((sample) => sample.rr_avg_ms !== null), [samples])

  const handleDelete = async () => {
    if (!window.confirm('Are you sure you want to delete this training? This cannot be undone.')) {
      return
    }
    setActionLoading(true)
    try {
      await trainingsApi.delete(trainingId)
      navigate('/')
    } catch {
      alert('Failed to delete training')
      setActionLoading(false)
    }
  }

  const handleStartEdit = () => {
    setEditName(training?.name ?? '')
    setIsEditing(true)
  }

  const handleSaveName = async () => {
    setActionLoading(true)
    try {
      const updated = await trainingsApi.updateName(trainingId, editName)
      setTraining(updated.data)
      setIsEditing(false)
    } catch {
      alert('Failed to update training name')
    } finally {
      setActionLoading(false)
    }
  }

  const handleCancelEdit = () => {
    setIsEditing(false)
    setEditName('')
  }

  const handleMarkCompleted = async () => {
    setActionLoading(true)
    try {
      const updated = await trainingsApi.stop(trainingId)
      setTraining(updated.data)
    } catch {
      alert('Failed to mark training as completed')
    } finally {
      setActionLoading(false)
    }
  }

  if (loading) {
    return <p>Loading training details...</p>
  }

  if (error) {
    return (
      <section>
        <p style={{ color: '#dc2626' }}>{error}</p>
        <Link to="/">Back</Link>
      </section>
    )
  }

  return (
    <section style={{ maxWidth: 1000, margin: '0 auto', display: 'grid', gap: 20 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {!isEditing ? (
            <>
              <h1 style={{ margin: 0 }}>{training?.name ?? 'Unnamed training'}</h1>
              <button
                type="button"
                onClick={handleStartEdit}
                disabled={actionLoading}
                style={{
                  padding: '4px 8px',
                  border: '1px solid #e5e7eb',
                  borderRadius: 4,
                  background: '#fff',
                  cursor: 'pointer',
                  fontSize: 12,
                }}
              >
                Edit
              </button>
            </>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <input
                type="text"
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
                disabled={actionLoading}
                style={{
                  padding: '8px 12px',
                  border: '1px solid #e5e7eb',
                  borderRadius: 6,
                  fontSize: 16,
                  fontWeight: 700,
                }}
              />
              <button
                type="button"
                onClick={handleSaveName}
                disabled={actionLoading}
                style={{
                  padding: '6px 12px',
                  border: 'none',
                  borderRadius: 4,
                  background: '#22c55e',
                  color: '#fff',
                  cursor: 'pointer',
                  fontSize: 12,
                  fontWeight: 600,
                }}
              >
                Save
              </button>
              <button
                type="button"
                onClick={handleCancelEdit}
                disabled={actionLoading}
                style={{
                  padding: '6px 12px',
                  border: '1px solid #e5e7eb',
                  borderRadius: 4,
                  background: '#fff',
                  cursor: 'pointer',
                  fontSize: 12,
                }}
              >
                Cancel
              </button>
            </div>
          )}
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          {training?.status === 'in_progress' && (
            <button
              type="button"
              onClick={handleMarkCompleted}
              disabled={actionLoading}
              style={{
                padding: '6px 12px',
                border: '1px solid #22c55e',
                borderRadius: 6,
                background: '#fff',
                color: '#22c55e',
                cursor: 'pointer',
                fontSize: 13,
                fontWeight: 600,
              }}
            >
              Mark as Completed
            </button>
          )}
          <button
            type="button"
            onClick={handleDelete}
            disabled={actionLoading}
            style={{
              padding: '6px 12px',
              border: '1px solid #dc2626',
              borderRadius: 6,
              background: '#fff',
              color: '#dc2626',
              cursor: 'pointer',
              fontSize: 13,
              fontWeight: 600,
            }}
          >
            Delete
          </button>
          <Link to="/" style={{ textDecoration: 'none', color: '#3b82f6', fontSize: 14 }}>
            Back
          </Link>
        </div>
      </div>

      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
        <StatCard label="Samples" value={stats?.total ?? 0} />
        <StatCard label="Avg HR" value={formatNumber(stats?.avg_hr ?? null)} unit="bpm" />
        <StatCard label="Max HR" value={stats?.max_hr ?? null} unit="bpm" />
        <StatCard label="HRV RMSSD" value={formatNumber(stats?.hrv_rmssd ?? null, 1)} unit="ms" />
      </div>

      <div style={{ border: '1px solid #eee', borderRadius: 8, padding: 12 }}>
        <h3 style={{ marginTop: 0 }}>Heart Rate</h3>
        <HRChart samples={samples} />
      </div>

      <div style={{ border: '1px solid #eee', borderRadius: 8, padding: 12 }}>
        <h3 style={{ marginTop: 0 }}>RR Intervals</h3>
        <RRChart samples={rrSamples} />
      </div>
    </section>
  )
}
