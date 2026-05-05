import { useState, useEffect } from 'react'
import axios from 'axios'
import PaperCard from '../components/PaperCard'

const API = 'http://localhost:8000'

const EXAMPLE_QUERIES = [
  'transformer attention mechanism',
  'federated learning privacy',
  'diffusion models image generation',
  'graph neural networks',
  'reinforcement learning robotics',
  'large language models reasoning',
  'object detection YOLO',
  'generative adversarial networks',
]

const CATEGORIES = [
  { value: '', label: 'All Categories' },
  { value: 'cs.LG', label: 'cs.LG — Machine Learning' },
  { value: 'cs.CV', label: 'cs.CV — Computer Vision' },
  { value: 'cs.CL', label: 'cs.CL — Computation & Language' },
  { value: 'cs.AI', label: 'cs.AI — Artificial Intelligence' },
  { value: 'cs.RO', label: 'cs.RO — Robotics' },
  { value: 'stat.ML', label: 'stat.ML — Statistics ML' },
  { value: 'cs.CR', label: 'cs.CR — Cryptography & Security' },
]

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [category, setCategory] = useState('')
  const [yearFrom, setYearFrom] = useState('')
  const [yearTo, setYearTo] = useState('')
  const [mode, setMode] = useState('hybrid')
  const [searched, setSearched] = useState(false)
  const [showFilters, setShowFilters] = useState(false)

  const handleSearch = async (q = query) => {
    if (!q.trim()) return
    setLoading(true)
    setError(null)
    setSearched(true)

    try {
      const params = { q: q.trim(), top_k: 20, mode }
      if (category) params.category = category
      if (yearFrom) params.year_from = yearFrom
      if (yearTo) params.year_to = yearTo

      const res = await axios.get(`${API}/api/search`, { params })
      setResults(res.data.results)
    } catch (err) {
      setError('Failed to connect to backend. Make sure the server is running.')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSearch()
  }

  const handleExample = (q) => {
    setQuery(q)
    handleSearch(q)
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-12">

      {/* Hero */}
      {!searched && (
        <div className="text-center mb-12">
          <h1 className="text-5xl font-bold text-white mb-4 leading-tight">
            Explore <span className="text-indigo-400">AI/ML Research</span>
          </h1>
          <p className="text-white/50 text-lg max-w-xl mx-auto">
            Search 719,818 papers with hybrid keyword + semantic search.
            Click any paper to get full analysis and research gaps.
          </p>
        </div>
      )}

      {/* Search bar */}
      <div className="flex gap-2 mb-4">
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Search papers... e.g. 'attention mechanism transformers'"
          className="flex-1 bg-[#14141e] border border-white/10 rounded-xl px-4 py-3 text-white placeholder-white/30 outline-none focus:border-indigo-500 transition-colors text-sm"
        />
        <button
          onClick={() => handleSearch()}
          disabled={loading}
          className="bg-indigo-500 hover:bg-indigo-600 disabled:opacity-50 text-white px-6 py-3 rounded-xl font-medium transition-colors text-sm"
        >
          {loading ? '...' : 'Search'}
        </button>
        <button
          onClick={() => setShowFilters(!showFilters)}
          className={`border px-4 py-3 rounded-xl text-sm transition-colors ${
            showFilters
              ? 'border-indigo-500 text-indigo-300 bg-indigo-500/10'
              : 'border-white/10 text-white/40 hover:border-white/30'
          }`}
        >
          Filters
        </button>
      </div>

      {/* Filters */}
      {showFilters && (
        <div className="bg-[#14141e] border border-white/10 rounded-xl p-4 mb-4 grid grid-cols-2 md:grid-cols-4 gap-3">
          <div>
            <label className="text-xs text-white/40 font-mono mb-1 block">Category</label>
            <select
              value={category}
              onChange={e => setCategory(e.target.value)}
              className="w-full bg-[#0a0a0f] border border-white/10 rounded-lg px-3 py-2 text-white text-xs outline-none"
            >
              {CATEGORIES.map(c => (
                <option key={c.value} value={c.value}>{c.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-white/40 font-mono mb-1 block">Year From</label>
            <input
              type="number"
              value={yearFrom}
              onChange={e => setYearFrom(e.target.value)}
              placeholder="2018"
              className="w-full bg-[#0a0a0f] border border-white/10 rounded-lg px-3 py-2 text-white text-xs outline-none"
            />
          </div>
          <div>
            <label className="text-xs text-white/40 font-mono mb-1 block">Year To</label>
            <input
              type="number"
              value={yearTo}
              onChange={e => setYearTo(e.target.value)}
              placeholder="2024"
              className="w-full bg-[#0a0a0f] border border-white/10 rounded-lg px-3 py-2 text-white text-xs outline-none"
            />
          </div>
          <div>
            <label className="text-xs text-white/40 font-mono mb-1 block">Search Mode</label>
            <select
              value={mode}
              onChange={e => setMode(e.target.value)}
              className="w-full bg-[#0a0a0f] border border-white/10 rounded-lg px-3 py-2 text-white text-xs outline-none"
            >
              <option value="hybrid">Hybrid (Best)</option>
              <option value="semantic">Semantic</option>
              <option value="keyword">Keyword</option>
            </select>
          </div>
        </div>
      )}

      {/* Example chips */}
      {!searched && (
        <div className="flex flex-wrap gap-2 mb-8 justify-center">
          {EXAMPLE_QUERIES.map(q => (
            <button
              key={q}
              onClick={() => handleExample(q)}
              className="text-xs font-mono px-3 py-1.5 rounded-full border border-white/10 text-white/40 hover:border-indigo-500/50 hover:text-indigo-300 transition-colors"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 mb-6 text-red-300 text-sm">
          {error}
        </div>
      )}

      {/* Results header */}
      {searched && !loading && (
        <div className="flex items-center justify-between mb-4">
          <p className="text-white/40 text-sm font-mono">
            {results.length > 0
              ? `${results.length} results for "${query}"`
              : `No results found for "${query}"`}
          </p>
          {results.length > 0 && (
            <span className="text-xs text-white/20 font-mono">{mode} search</span>
          )}
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="bg-[#14141e] border border-white/8 rounded-xl p-5 animate-pulse">
              <div className="h-3 bg-white/10 rounded mb-3 w-1/3"></div>
              <div className="h-4 bg-white/10 rounded mb-2"></div>
              <div className="h-4 bg-white/10 rounded mb-4 w-3/4"></div>
              <div className="h-3 bg-white/5 rounded mb-1"></div>
              <div className="h-3 bg-white/5 rounded w-4/5"></div>
            </div>
          ))}
        </div>
      )}

      {/* Results grid */}
      {!loading && results.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {results.map((paper, i) => (
            <PaperCard key={paper.id} paper={paper} index={i} />
          ))}
        </div>
      )}

      {/* Empty state */}
      {searched && !loading && results.length === 0 && !error && (
        <div className="text-center py-20 text-white/30">
          <div className="text-4xl mb-4">🔍</div>
          <p className="text-lg">No papers found</p>
          <p className="text-sm mt-2">Try a different query or remove filters</p>
        </div>
      )}
    </div>
  )
}