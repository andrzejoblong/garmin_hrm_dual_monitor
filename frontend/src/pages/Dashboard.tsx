import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { trainingsApi, type Training } from '../api/client'
import { TrainingCard } from '../components/TrainingCard'

export default function Dashboard() {
  const navigate = useNavigate()
  const [trainings, setTrainings] = useState<Training[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [hasMore, setHasMore] = useState(false)
  const limit = 10

  useEffect(() => {
    const fetchTrainings = async () => {
      setLoading(true)
      try {
        const offset = (page - 1) * limit
        const response = await trainingsApi.list({ limit: limit + 1, offset })
        const data = response.data
        setHasMore(data.length > limit)
        setTrainings(data.slice(0, limit))
      } catch {
        setError('Failed to load trainings')
      } finally {
        setLoading(false)
      }
    }

    void fetchTrainings()
  }, [page])

  if (loading) {
    return <p>Loading trainings...</p>
  }

  if (error) {
    return <p style={{ color: '#dc2626' }}>{error}</p>
  }

  if (trainings.length === 0) {
    return <p>No trainings yet</p>
  }

  return (
    <section style={{ maxWidth: 900, margin: '0 auto' }}>
      <h1 style={{ marginBottom: 16 }}>Trainings</h1>
      <div style={{ display: 'grid', gap: 12 }}>
        {trainings.map((training) => (
          <TrainingCard
            key={training.id}
            training={training}
            onClick={() => navigate(`/training/${training.id}`)}
          />
        ))}
      </div>
      {trainings.length > 0 && (
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginTop: 20,
            padding: '12px 0',
          }}
        >
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            style={{
              padding: '8px 16px',
              border: '1px solid #e5e7eb',
              borderRadius: 6,
              background: page === 1 ? '#f3f4f6' : '#fff',
              cursor: page === 1 ? 'not-allowed' : 'pointer',
              color: page === 1 ? '#9ca3af' : '#000',
            }}
          >
            Previous
          </button>
          <span style={{ fontSize: 14, color: '#6b7280' }}>Page {page}</span>
          <button
            type="button"
            onClick={() => setPage((p) => p + 1)}
            disabled={!hasMore}
            style={{
              padding: '8px 16px',
              border: '1px solid #e5e7eb',
              borderRadius: 6,
              background: !hasMore ? '#f3f4f6' : '#fff',
              cursor: !hasMore ? 'not-allowed' : 'pointer',
              color: !hasMore ? '#9ca3af' : '#000',
            }}
          >
            Next
          </button>
        </div>
      )}
    </section>
  )
}
