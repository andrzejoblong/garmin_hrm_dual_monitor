import { BrowserRouter, Link, Route, Routes } from 'react-router-dom'

import Dashboard from './pages/Dashboard'
import LiveView from './pages/LiveView'
import TrainingDetail from './pages/TrainingDetail'

function App() {
  return (
    <BrowserRouter>
      <nav
        style={{
          padding: '10px 20px',
          borderBottom: '1px solid #eee',
          display: 'flex',
          gap: 20,
          alignItems: 'center',
        }}
      >
        <Link to="/">Trainings</Link>
        <Link to="/live">Live</Link>
      </nav>
      <main style={{ padding: 20 }}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/training/:id" element={<TrainingDetail />} />
          <Route path="/live" element={<LiveView />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}

export default App
