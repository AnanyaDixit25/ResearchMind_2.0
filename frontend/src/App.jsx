import { Routes, Route } from 'react-router-dom'
import SearchPage from './pages/SearchPage'
import PaperPage from './pages/PaperPage'
import Navbar from './components/Navbar'

export default function App() {
  return (
    <div className="min-h-screen bg-[#0a0a0f]">
      <Navbar />
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/paper/:id" element={<PaperPage />} />
      </Routes>
    </div>
  )
}