import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import axios from 'axios'

const API = 'http://localhost:8000'

function SectionCard({ title, content, color = 'indigo' }) {
  const colors = {
    indigo: 'border-indigo-500/30 bg-indigo-500/5',
    teal: 'border-teal-500/30 bg-teal-500/5',
    amber: 'border-amber-500/30 bg-amber-500/5',
    purple: 'border-purple-500/30 bg-purple-500/5',
  }
  return (
    <div className={`border rounded-xl p-5 ${colors[color]}`}>
      <div className="text-xs font-mono text-white/40 uppercase tracking-widest mb-3">{title}</div>
      <p className="text-white/80 text-sm leading-relaxed">{content}</p>
    </div>
  )
}

function RelatedPaperCard({ paper }) {
  return (
    <div
      className="bg-[#1a1a28] border border-white/8 rounded-xl p-4 cursor-pointer hover:border-indigo-500/40 transition-colors"
      onClick={() => paper.arxiv_url && window.open(paper.arxiv_url, '_blank')}
    >
      <div className="text-sm font-medium text-white leading-snug mb-2 line-clamp-2">
        {paper.title}
      </div>
      <div className="flex items-center justify-between">
        <span className="text-xs text-white/30 font-mono truncate">
          {paper.authors?.split(',')[0]}{paper.authors?.includes(',') ? ' et al.' : ''}
        </span>
        <div className="flex items-center gap-2 flex-shrink-0 ml-2">
          {paper.year && (
            <span className="text-xs text-white/20 font-mono">{paper.year}</span>
          )}
          {paper.citations > 0 && (
            <span className="text-xs bg-white/10 text-white/40 px-2 py-0.5 rounded font-mono">
              {paper.citations} citations
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

export default function PaperPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [paper, setPaper] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Agent 2 state
  const [litData, setLitData] = useState(null)
  const [litLoading, setLitLoading] = useState(false)
  const [litError, setLitError] = useState(null)
  const [litStarted, setLitStarted] = useState(false)
  const litResultsRef = useRef(null)

  // Agent 3 state
  const [hypData, setHypData] = useState(null)
  const [hypLoading, setHypLoading] = useState(false)
  const [hypError, setHypError] = useState(null)
  const [hypStarted, setHypStarted] = useState(false)
  const hypResultsRef = useRef(null)

  // Agent 4 state
  const [pipeData, setPipeData] = useState(null)
  const [pipeLoading, setPipeLoading] = useState(false)
  const [pipeError, setPipeError] = useState(null)
  const [pipeStarted, setPipeStarted] = useState(false)
  const pipeResultsRef = useRef(null)

  // Agent 5 state
  const [qaStarted, setQaStarted] = useState(false)
  const [qaMessages, setQaMessages] = useState([])
  const [qaInput, setQaInput] = useState('')
  const [qaLoading, setQaLoading] = useState(false)
  const qaBottomRef = useRef(null)

  useEffect(() => {
    const fetchPaper = async () => {
      try {
        const res = await axios.get(`${API}/api/paper/${id}`)
        setPaper(res.data)
      } catch (err) {
        setError('Paper not found')
      } finally {
        setLoading(false)
      }
    }
    fetchPaper()
  }, [id])

  const runLiteratureAgent = async () => {
    setLitStarted(true)
    setLitLoading(true)
    setLitError(null)
    try {
      const res = await axios.get(`${API}/api/paper/${id}/literature`, { timeout: 120000 })
      setLitData(res.data)
      setTimeout(() => litResultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 200)
    } catch (err) {
      setLitError('Literature agent failed. Try again.')
    } finally {
      setLitLoading(false)
    }
  }

  const runHypothesisAgent = async () => {
    setHypStarted(true)
    setHypLoading(true)
    setHypError(null)
    try {
      const res = await axios.get(`${API}/api/paper/${id}/hypothesis`, { timeout: 30000 })
      setHypData(res.data)
      setTimeout(() => hypResultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 200)
    } catch (err) {
      setHypError('Hypothesis agent failed. Try again.')
    } finally {
      setHypLoading(false)
    }
  }

  const runPipelineAgent = async () => {
    setPipeStarted(true)
    setPipeLoading(true)
    setPipeError(null)
    try {
      const res = await axios.get(`${API}/api/paper/${id}/pipeline`, { timeout: 15000 })
      setPipeData(res.data)
      setTimeout(() => pipeResultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 200)
    } catch (err) {
      setPipeError('Pipeline agent failed. Try again.')
    } finally {
      setPipeLoading(false)
    }
  }

  const askQuestion = async (question) => {
    const q = question || qaInput.trim()
    if (!q) return
    setQaStarted(true)
    setQaInput('')
    setQaMessages(prev => [...prev, { role: 'user', content: q }])
    setQaLoading(true)
    try {
      const res = await axios.get(`${API}/api/paper/${id}/qa`, { params: { q }, timeout: 60000 })
      setQaMessages(prev => [...prev, {
        role: 'assistant',
        content: res.data.answer,
        section: res.data.source_section,
        passage: res.data.source_passage,
        confidence: res.data.confidence,
        extracted: res.data.extracted_span
      }])
    } catch (err) {
      setQaMessages(prev => [...prev, { role: 'assistant', content: 'Failed to get answer. Try again.', error: true }])
    } finally {
      setQaLoading(false)
      setTimeout(() => qaBottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 100)
    }
  }

  if (loading) return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      <div className="animate-pulse space-y-4">
        <div className="h-8 bg-white/10 rounded w-3/4"></div>
        <div className="h-4 bg-white/5 rounded w-1/2"></div>
        <div className="h-32 bg-white/5 rounded"></div>
      </div>
    </div>
  )

  if (error) return (
    <div className="max-w-4xl mx-auto px-4 py-12 text-center text-white/40">
      <p>{error}</p>
      <button onClick={() => navigate('/')} className="mt-4 text-indigo-400">Back to search</button>
    </div>
  )

  const authors = paper.authors ? paper.authors.split(',').slice(0, 6).join(', ') : 'Unknown'

  return (
    <div className="max-w-4xl mx-auto px-4 py-10">

      <button onClick={() => navigate(-1)} className="text-white/40 hover:text-white text-sm mb-6 flex items-center gap-2 transition-colors">
        ← Back to results
      </button>

      {/* Paper header */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <div className="flex flex-wrap gap-2 mb-4">
          {paper.primary_category && (
            <span className="text-xs font-mono px-2 py-1 rounded border bg-indigo-500/20 text-indigo-300 border-indigo-500/30">
              {paper.primary_category}
            </span>
          )}
          {paper.published_date && (
            <span className="text-xs font-mono px-2 py-1 rounded border border-white/10 text-white/40">
              {paper.published_date.slice(0, 7)}
            </span>
          )}
        </div>
        <h1 className="text-2xl font-bold text-white leading-tight mb-4">{paper.title}</h1>
        <p className="text-white/50 text-sm font-mono mb-6">{authors}</p>
        <div className="flex flex-wrap gap-3">
          <button onClick={() => window.open(paper.arxiv_url, '_blank')} className="bg-indigo-500 hover:bg-indigo-600 text-white text-sm px-4 py-2 rounded-lg transition-colors">View on arXiv ↗</button>
          <button onClick={() => window.open(paper.pdf_url, '_blank')} className="border border-white/10 hover:border-white/30 text-white/60 hover:text-white text-sm px-4 py-2 rounded-lg transition-colors">Download PDF ↗</button>
          <button onClick={() => window.open(paper.ar5iv_url, '_blank')} className="border border-white/10 hover:border-white/30 text-white/60 hover:text-white text-sm px-4 py-2 rounded-lg transition-colors">Read Full HTML ↗</button>
        </div>
      </div>

      {/* Abstract */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <h2 className="text-xs font-mono text-white/40 uppercase tracking-widest mb-4">Abstract</h2>
        <p className="text-white/80 leading-relaxed text-sm">{paper.abstract}</p>
      </div>

      {/* ── Agent 2 — Literature Agent ── */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <span className="text-xl">🔬</span>
            <h2 className="text-white font-semibold">Literature Agent</h2>
            {litData && !litLoading && <span className="text-xs font-mono bg-teal-500/20 text-teal-300 border border-teal-500/30 px-2 py-0.5 rounded">Complete</span>}
            {litLoading && <span className="text-xs font-mono bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 px-2 py-0.5 rounded animate-pulse">Analyzing...</span>}
          </div>
          {!litStarted && <button onClick={runLiteratureAgent} className="bg-indigo-500 hover:bg-indigo-600 text-white text-sm px-5 py-2.5 rounded-xl transition-colors font-medium">Run Agent ▶</button>}
        </div>
        <p className="text-white/40 text-xs mb-6">Fetches full paper text · summarizes each section · finds related papers</p>
        {!litStarted && (
          <div className="text-center py-10 text-white/20 border border-dashed border-white/10 rounded-xl">
            <div className="text-4xl mb-3">🔬</div>
            <p className="text-sm">Click "Run Agent ▶" to analyze this paper</p>
            <p className="text-xs mt-1 font-mono">Takes 30–60 seconds · runs fully on your machine</p>
          </div>
        )}
        {litLoading && (
          <div className="space-y-4 py-4">
            {['Fetching full paper text from ar5iv...', 'Running BART summarization on each section...', 'Fetching metadata from Semantic Scholar...'].map((step, i) => (
              <div key={i} className="flex items-center gap-3 text-sm text-white/50">
                <div className="w-4 h-4 border-2 border-indigo-500/40 border-t-indigo-400 rounded-full animate-spin flex-shrink-0"></div>
                {step}
              </div>
            ))}
            <p className="text-xs text-white/20 font-mono pt-2">BART is a large model — please wait...</p>
          </div>
        )}
        {litError && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-300 text-sm flex items-center justify-between">
            <span>{litError}</span>
            <button onClick={runLiteratureAgent} className="underline ml-4 flex-shrink-0">Retry</button>
          </div>
        )}
        {litData && !litLoading && (
          <div className="space-y-6" ref={litResultsRef}>
            {litData.tldr && (
              <div className="bg-teal-500/10 border border-teal-500/30 rounded-xl p-5">
                <div className="text-xs font-mono text-teal-400 uppercase tracking-widest mb-2">TL;DR — Semantic Scholar</div>
                <p className="text-white text-sm leading-relaxed">{litData.tldr}</p>
              </div>
            )}
            {litData.citation_count > 0 && (
              <div className="flex gap-3 flex-wrap">
                <div className="bg-white/5 border border-white/10 rounded-xl px-5 py-3 text-center min-w-[90px]">
                  <div className="text-2xl font-bold text-white">{litData.citation_count.toLocaleString()}</div>
                  <div className="text-xs text-white/40 font-mono mt-1">citations</div>
                </div>
                <div className="bg-white/5 border border-white/10 rounded-xl px-5 py-3 text-center min-w-[90px]">
                  <div className="text-2xl font-bold text-indigo-300">{litData.influential_citations.toLocaleString()}</div>
                  <div className="text-xs text-white/40 font-mono mt-1">influential</div>
                </div>
                <div className="bg-white/5 border border-white/10 rounded-xl px-5 py-3 text-center min-w-[90px]">
                  <div className="text-2xl font-bold text-white">{litData.reference_count}</div>
                  <div className="text-xs text-white/40 font-mono mt-1">references</div>
                </div>
              </div>
            )}
            {litData.full_text_available && Object.keys(litData.summaries).length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Section Summaries — from full paper text</div>
                <div className="space-y-3">
                  {litData.summaries.introduction && <SectionCard title="Introduction" content={litData.summaries.introduction} color="indigo" />}
                  {litData.summaries.methodology && <SectionCard title="Methodology" content={litData.summaries.methodology} color="purple" />}
                  {litData.summaries.related_work && <SectionCard title="Related Work" content={litData.summaries.related_work} color="amber" />}
                  {litData.summaries.conclusion && <SectionCard title="Conclusion" content={litData.summaries.conclusion} color="teal" />}
                </div>
              </div>
            )}
            {!litData.full_text_available && litData.summaries?.abstract_summary && (
              <SectionCard title="Abstract Summary" content={litData.summaries.abstract_summary} color="amber" />
            )}
            {litData.related_papers?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Related Papers — Semantic Scholar</div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {litData.related_papers.map((p, i) => <RelatedPaperCard key={i} paper={p} />)}
                </div>
              </div>
            )}
            {!litData.full_text_available && (
              <p className="text-xs text-white/20 font-mono p-3 bg-white/5 rounded-lg">Full text not available on ar5iv. Abstract summary shown instead.</p>
            )}
          </div>
        )}
      </div>

      {/* ── Agent 3 — Hypothesis Agent ── */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <span className="text-xl">💡</span>
            <h2 className="text-white font-semibold">Hypothesis Agent</h2>
            {hypData && !hypLoading && <span className="text-xs font-mono bg-teal-500/20 text-teal-300 border border-teal-500/30 px-2 py-0.5 rounded">Complete</span>}
            {hypLoading && <span className="text-xs font-mono bg-amber-500/20 text-amber-300 border border-amber-500/30 px-2 py-0.5 rounded animate-pulse">Analyzing...</span>}
          </div>
          {!hypStarted && <button onClick={runHypothesisAgent} className="bg-amber-500 hover:bg-amber-600 text-white text-sm px-5 py-2.5 rounded-xl transition-colors font-medium">Run Agent ▶</button>}
        </div>
        <p className="text-white/40 text-xs mb-6">Extracts keywords · identifies research gaps · proposes novel directions · fetches SOTA benchmarks</p>
        {!hypStarted && (
          <div className="text-center py-10 text-white/20 border border-dashed border-white/10 rounded-xl">
            <div className="text-4xl mb-3">💡</div>
            <p className="text-sm">Click "Run Agent ▶" to find research gaps</p>
            <p className="text-xs mt-1 font-mono">Takes ~5 seconds · KeyBERT + PapersWithCode</p>
          </div>
        )}
        {hypLoading && (
          <div className="space-y-4 py-4">
            {['Extracting keywords with KeyBERT...', 'Matching research gaps from knowledge base...', 'Fetching SOTA benchmarks from PapersWithCode...'].map((step, i) => (
              <div key={i} className="flex items-center gap-3 text-sm text-white/50">
                <div className="w-4 h-4 border-2 border-amber-500/40 border-t-amber-400 rounded-full animate-spin flex-shrink-0"></div>
                {step}
              </div>
            ))}
          </div>
        )}
        {hypError && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-300 text-sm flex items-center justify-between">
            <span>{hypError}</span>
            <button onClick={runHypothesisAgent} className="underline ml-4">Retry</button>
          </div>
        )}
        {hypData && !hypLoading && (
          <div className="space-y-6" ref={hypResultsRef}>
            {hypData.keywords?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Extracted Keywords</div>
                <div className="flex flex-wrap gap-2">
                  {hypData.keywords.map((kw, i) => (
                    <span key={i} className="text-xs font-mono px-3 py-1 rounded-full bg-white/5 border border-white/10 text-white/60">{kw}</span>
                  ))}
                </div>
              </div>
            )}
            {hypData.research_gaps?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Research Gaps</div>
                <div className="space-y-2">
                  {hypData.research_gaps.map((gap, i) => (
                    <div key={i} className="flex gap-3 bg-amber-500/5 border border-amber-500/20 rounded-xl p-4">
                      <span className="text-amber-400 font-mono text-xs flex-shrink-0 mt-0.5">G{i + 1}</span>
                      <p className="text-white/80 text-sm leading-relaxed">{gap}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {hypData.research_directions?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Proposed Research Directions</div>
                <div className="space-y-2">
                  {hypData.research_directions.slice(0, 6).map((dir, i) => (
                    <div key={i} className="flex gap-3 bg-indigo-500/5 border border-indigo-500/20 rounded-xl p-4">
                      <span className="text-indigo-400 font-mono text-xs flex-shrink-0 mt-0.5">D{i + 1}</span>
                      <p className="text-white/80 text-sm leading-relaxed">{dir}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {hypData.pwc_task && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">SOTA Benchmarks — PapersWithCode</div>
                <div className="bg-white/5 border border-white/10 rounded-xl p-4 mb-3 flex items-center justify-between">
                  <span className="text-white text-sm font-medium">{hypData.pwc_task}</span>
                  <button onClick={() => window.open(hypData.pwc_url, '_blank')} className="text-xs text-indigo-400 hover:text-indigo-300 font-mono">View on PWC ↗</button>
                </div>
                {hypData.sota_results?.length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="border-b border-white/10">
                          <th className="text-left text-white/40 font-mono pb-2 pr-4">Model</th>
                          <th className="text-left text-white/40 font-mono pb-2 pr-4">Paper</th>
                          <th className="text-left text-white/40 font-mono pb-2">Year</th>
                        </tr>
                      </thead>
                      <tbody>
                        {hypData.sota_results.map((r, i) => (
                          <tr key={i} className="border-b border-white/5">
                            <td className="text-white/70 py-2 pr-4 font-mono">{r.model || '—'}</td>
                            <td className="text-white/50 py-2 pr-4 max-w-xs truncate">{r.paper || '—'}</td>
                            <td className="text-white/30 py-2 font-mono">{r.year || '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
            {hypData.interdisciplinary && (
              <div className="bg-purple-500/5 border border-purple-500/20 rounded-xl p-5">
                <div className="text-xs font-mono text-purple-400 uppercase tracking-widest mb-2">Interdisciplinary Opportunity</div>
                <p className="text-white/80 text-sm leading-relaxed">{hypData.interdisciplinary}</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* ── Agent 4 — Pipeline Agent ── */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <span className="text-xl">⚗️</span>
            <h2 className="text-white font-semibold">Pipeline Agent</h2>
            {pipeData && !pipeLoading && <span className="text-xs font-mono bg-teal-500/20 text-teal-300 border border-teal-500/30 px-2 py-0.5 rounded">Complete</span>}
            {pipeLoading && <span className="text-xs font-mono bg-purple-500/20 text-purple-300 border border-purple-500/30 px-2 py-0.5 rounded animate-pulse">Generating...</span>}
          </div>
          {!pipeStarted && <button onClick={runPipelineAgent} className="bg-purple-500 hover:bg-purple-600 text-white text-sm px-5 py-2.5 rounded-xl transition-colors font-medium">Run Agent ▶</button>}
        </div>
        <p className="text-white/40 text-xs mb-6">Classifies task · recommends models · suggests datasets · defines evaluation metrics · shows full pipeline</p>
        {!pipeStarted && (
          <div className="text-center py-10 text-white/20 border border-dashed border-white/10 rounded-xl">
            <div className="text-4xl mb-3">⚗️</div>
            <p className="text-sm">Click "Run Agent ▶" to generate ML pipeline</p>
            <p className="text-xs mt-1 font-mono">Instant · no model needed · pure knowledge base</p>
          </div>
        )}
        {pipeLoading && (
          <div className="space-y-4 py-4">
            {['Classifying research task...', 'Selecting recommended models...', 'Building pipeline steps...'].map((step, i) => (
              <div key={i} className="flex items-center gap-3 text-sm text-white/50">
                <div className="w-4 h-4 border-2 border-purple-500/40 border-t-purple-400 rounded-full animate-spin flex-shrink-0"></div>
                {step}
              </div>
            ))}
          </div>
        )}
        {pipeError && (
          <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-300 text-sm flex items-center justify-between">
            <span>{pipeError}</span>
            <button onClick={runPipelineAgent} className="underline ml-4">Retry</button>
          </div>
        )}
        {pipeData && !pipeLoading && (
          <div className="space-y-6" ref={pipeResultsRef}>
            <div className="bg-purple-500/10 border border-purple-500/30 rounded-xl p-5">
              <div className="text-xs font-mono text-purple-400 uppercase tracking-widest mb-1">Detected Task</div>
              <div className="text-white font-semibold text-lg">{pipeData.task_name}</div>
              <div className="text-white/50 text-sm mt-1">{pipeData.task_description}</div>
            </div>
            {pipeData.pipeline_steps?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-4">ML Pipeline — End to End</div>
                <div className="flex flex-col gap-2">
                  {pipeData.pipeline_steps.map((step, i) => {
                    const typeColors = {
                      data: 'border-blue-500/40 bg-blue-500/10 text-blue-400',
                      process: 'border-yellow-500/40 bg-yellow-500/10 text-yellow-400',
                      model: 'border-purple-500/40 bg-purple-500/10 text-purple-400',
                      train: 'border-green-500/40 bg-green-500/10 text-green-400',
                      eval: 'border-teal-500/40 bg-teal-500/10 text-teal-400',
                    }
                    const colorStr = typeColors[step.type] || typeColors.data
                    const [borderC, bgC, textC] = colorStr.split(' ')
                    return (
                      <div key={step.id} className="flex items-center gap-3">
                        <div className={`border rounded-xl p-4 flex-1 flex items-center gap-4 ${borderC} ${bgC}`}>
                          <div className={`text-xs font-mono font-bold flex-shrink-0 ${textC}`}>{String(i + 1).padStart(2, '0')}</div>
                          <div className="flex-1">
                            <div className="text-white text-sm font-medium">{step.name}</div>
                            <div className="text-white/50 text-xs mt-0.5">{step.desc}</div>
                          </div>
                          <div className={`text-xs font-mono px-2 py-0.5 rounded border ${borderC} ${bgC} ${textC}`}>{step.type}</div>
                        </div>
                        {i < pipeData.pipeline_steps.length - 1 && (
                          <div className="text-white/20 text-lg flex-shrink-0 w-6 text-center">↓</div>
                        )}
                      </div>
                    )
                  })}
                </div>
              </div>
            )}
            {pipeData.recommended_models?.length > 0 && (
              <div>
                <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Recommended Models</div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {pipeData.recommended_models.map((model, i) => (
                    <div key={i} className="bg-white/5 border border-white/10 rounded-xl p-4">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-white font-medium text-sm">{model.name}</span>
                        <span className="text-xs font-mono bg-white/10 text-white/50 px-2 py-0.5 rounded">{model.type}</span>
                      </div>
                      <p className="text-white/40 text-xs">{model.notes}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {pipeData.recommended_datasets?.length > 0 && (
                <div>
                  <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Recommended Datasets</div>
                  <div className="space-y-2">
                    {pipeData.recommended_datasets.map((ds, i) => (
                      <div key={i} className="bg-blue-500/5 border border-blue-500/20 rounded-xl p-3">
                        <div className="text-white text-sm font-medium">{ds.name}</div>
                        <div className="flex gap-3 mt-1">
                          <span className="text-xs text-white/30 font-mono">{ds.size}</span>
                          {ds.classes !== '—' && <span className="text-xs text-white/30 font-mono">{ds.classes} classes</span>}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {pipeData.evaluation_metrics?.length > 0 && (
                <div>
                  <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Evaluation Metrics</div>
                  <div className="flex flex-wrap gap-2">
                    {pipeData.evaluation_metrics.map((metric, i) => (
                      <span key={i} className="text-xs font-mono px-3 py-2 rounded-lg bg-teal-500/10 border border-teal-500/20 text-teal-300">{metric}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ── Agent 5 — Q&A Agent ── */}
      <div className="bg-[#14141e] border border-white/10 rounded-2xl p-8 mb-6">
        <div className="flex items-center gap-3 mb-2">
          <span className="text-xl">💬</span>
          <h2 className="text-white font-semibold">Q&A Agent</h2>
          <span className="text-xs font-mono bg-green-500/20 text-green-300 border border-green-500/30 px-2 py-0.5 rounded">Interactive</span>
        </div>
        <p className="text-white/40 text-xs mb-6">Ask any question about this paper · hybrid semantic + extractive + generative pipeline</p>

        {!qaStarted && (
          <div className="mb-4">
            <div className="text-xs font-mono text-white/30 uppercase tracking-widest mb-3">Suggested Questions</div>
            <div className="flex flex-wrap gap-2">
              {[
                "What is the main contribution?",
                "What dataset was used?",
                "What baseline models were compared?",
                "What are the limitations?",
                "What future work is suggested?",
                "How does the proposed method work?",
                "What evaluation metrics were used?",
                "What problem does this paper solve?",
              ].map((q, i) => (
                <button
                  key={i}
                  onClick={() => askQuestion(q)}
                  className="text-xs px-3 py-1.5 rounded-lg border border-white/10 text-white/50 hover:border-indigo-500/50 hover:text-indigo-300 transition-colors font-mono"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {qaMessages.length > 0 && (
          <div className="space-y-4 mb-4 max-h-[600px] overflow-y-auto">
            {qaMessages.map((msg, i) => (
              <div key={i}>
                {msg.role === 'user' ? (
                  <div className="flex justify-end">
                    <div className="bg-indigo-500/20 border border-indigo-500/30 rounded-2xl rounded-tr-sm px-4 py-3 max-w-xl">
                      <p className="text-white text-sm">{msg.content}</p>
                    </div>
                  </div>
                ) : (
                  <div className="flex justify-start">
                    <div className="max-w-2xl space-y-2">
                      <div className={`rounded-2xl rounded-tl-sm px-4 py-3 ${msg.error ? 'bg-red-500/10 border border-red-500/20' : 'bg-white/5 border border-white/10'}`}>
                        <p className="text-white text-sm leading-relaxed">{msg.content}</p>
                      </div>
                      {msg.section && (
                        <div className="px-2">
                          <span className="text-xs font-mono text-white/20">from: {msg.section}</span>
                          {msg.confidence > 0 && (
                            <span className="text-xs font-mono text-white/20 ml-3">confidence: {(msg.confidence * 100).toFixed(0)}%</span>
                          )}
                        </div>
                      )}
                      {msg.passage && (
                        <details className="px-2">
                          <summary className="text-xs text-white/20 cursor-pointer hover:text-white/40 font-mono">view source passage</summary>
                          <div className="mt-2 bg-white/5 border border-white/10 rounded-lg p-3">
                            <p className="text-white/50 text-xs leading-relaxed">{msg.passage}</p>
                          </div>
                        </details>
                      )}
                    </div>
                  </div>
                )}
              </div>
            ))}
            {qaLoading && (
              <div className="flex justify-start">
                <div className="bg-white/5 border border-white/10 rounded-2xl rounded-tl-sm px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-white/40 rounded-full animate-bounce" style={{animationDelay: '0ms'}}></div>
                    <div className="w-2 h-2 bg-white/40 rounded-full animate-bounce" style={{animationDelay: '150ms'}}></div>
                    <div className="w-2 h-2 bg-white/40 rounded-full animate-bounce" style={{animationDelay: '300ms'}}></div>
                  </div>
                </div>
              </div>
            )}
            <div ref={qaBottomRef} />
          </div>
        )}

        {qaStarted && !qaLoading && (
          <div className="flex flex-wrap gap-2 mb-4">
            {["What dataset was used?", "What are the limitations?", "What future work is suggested?", "What evaluation metrics were used?"].map((q, i) => (
              <button key={i} onClick={() => askQuestion(q)} className="text-xs px-3 py-1.5 rounded-lg border border-white/10 text-white/40 hover:border-indigo-500/50 hover:text-indigo-300 transition-colors font-mono">{q}</button>
            ))}
          </div>
        )}

        <div className="flex gap-2">
          <input
            type="text"
            value={qaInput}
            onChange={e => setQaInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && !qaLoading && askQuestion()}
            placeholder="Ask anything about this paper..."
            disabled={qaLoading}
            className="flex-1 bg-[#0a0a0f] border border-white/10 rounded-xl px-4 py-3 text-white text-sm placeholder-white/20 outline-none focus:border-indigo-500 transition-colors disabled:opacity-50"
          />
          <button
            onClick={() => askQuestion()}
            disabled={qaLoading || !qaInput.trim()}
            className="bg-green-500 hover:bg-green-600 disabled:opacity-40 text-white px-5 py-3 rounded-xl transition-colors text-sm font-medium flex-shrink-0"
          >
            Ask
          </button>
        </div>
      </div>

    </div>
  )
}