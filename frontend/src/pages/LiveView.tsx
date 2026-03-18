import { useEffect, useMemo, useRef, useState } from 'react'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import type { LiveHREvent } from '../api/client'

const MAX_EVENTS = 500

export default function LiveView() {
  const [events, setEvents] = useState<LiveHREvent[]>([])
  const [status, setStatus] = useState<'connecting' | 'connected' | 'disconnected'>('connecting')

  const reconnectTimerRef = useRef<number | null>(null)
  const shouldReconnectRef = useRef(true)

  useEffect(() => {
    let socket: WebSocket | null = null

    const connect = () => {
      setStatus('connecting')
      socket = new WebSocket('ws://localhost:8000/ws/live')

      socket.onopen = () => {
        setStatus('connected')
      }

      socket.onmessage = (messageEvent) => {
        try {
          const event = JSON.parse(messageEvent.data) as LiveHREvent
          setEvents((prev) => [...prev, event].slice(-MAX_EVENTS))
        } catch {
          return
        }
      }

      socket.onclose = () => {
        setStatus('disconnected')
        if (shouldReconnectRef.current) {
          reconnectTimerRef.current = window.setTimeout(connect, 3000)
        }
      }

      socket.onerror = () => {
        socket?.close()
      }
    }

    connect()

    return () => {
      shouldReconnectRef.current = false
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current)
      }
      socket?.close()
    }
  }, [])

  const current = events[events.length - 1]
  const chartData = useMemo(
    () =>
      events.map((event, index) => ({
        idx: index + 1,
        hr: event.heart_rate,
      })),
    [events],
  )

  return (
    <section style={{ maxWidth: 1000, margin: '0 auto', display: 'grid', gap: 16 }}>
      <h1 style={{ marginBottom: 0 }}>Live View</h1>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span
          style={{
            width: 10,
            height: 10,
            borderRadius: '50%',
            background: status === 'connected' ? '#22c55e' : status === 'connecting' ? '#f59e0b' : '#ef4444',
          }}
        />
        <span style={{ textTransform: 'capitalize' }}>{status}</span>
      </div>

      <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 20 }}>
        <div style={{ fontSize: 12, color: '#6b7280' }}>Current Heart Rate</div>
        <div style={{ fontSize: 64, fontWeight: 800, lineHeight: 1 }}>
          {current?.heart_rate ?? '—'}
          <span style={{ fontSize: 18, marginLeft: 8 }}>bpm</span>
        </div>
        <div style={{ marginTop: 8, color: current?.contact_detected ? '#16a34a' : '#dc2626' }}>
          Contact: {current?.contact_detected ? 'Detected' : 'Not detected'}
        </div>
      </div>

      <div style={{ border: '1px solid #e5e7eb', borderRadius: 10, padding: 12 }}>
        <h3 style={{ marginTop: 0 }}>Last {MAX_EVENTS} Events</h3>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={chartData}>
            <XAxis dataKey="idx" tick={{ fontSize: 10 }} />
            <YAxis domain={['auto', 'auto']} />
            <Tooltip />
            <Line dataKey="hr" type="monotone" stroke="#ef4444" dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
