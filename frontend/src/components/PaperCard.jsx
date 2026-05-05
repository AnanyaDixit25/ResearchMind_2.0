import { useNavigate } from 'react-router-dom'

const CATEGORY_COLORS = {
  'cs.LG': 'bg-purple-500/20 text-purple-300 border-purple-500/30',
  'cs.CV': 'bg-blue-500/20 text-blue-300 border-blue-500/30',
  'cs.CL': 'bg-green-500/20 text-green-300 border-green-500/30',
  'cs.AI': 'bg-yellow-500/20 text-yellow-300 border-yellow-500/30',
  'cs.RO': 'bg-red-500/20 text-red-300 border-red-500/30',
  'stat.ML': 'bg-pink-500/20 text-pink-300 border-pink-500/30',
}

function getCategoryColor(cat) {
  return CATEGORY_COLORS[cat] || 'bg-white/10 text-white/50 border-white/20'
}

export default function PaperCard({ paper, index }) {
  const navigate = useNavigate()

  const handleClick = () => {
    navigate(`/paper/${encodeURIComponent(paper.id)}`)
  }

  const authorList = paper.authors ? paper.authors.split(',') : []
  const authors = authorList.slice(0, 3).join(', ') + (authorList.length > 3 ? ' et al.' : '')

  return (
    <div
      onClick={handleClick}
      className="bg-[#14141e] border border-white/8 rounded-xl p-5 cursor-pointer hover:border-indigo-500/50 hover:bg-[#16162a] transition-all duration-200 group"
    >
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-2 flex-wrap">
          {paper.primary_category && (
            <span className={`text-xs font-mono px-2 py-0.5 rounded border ${getCategoryColor(paper.primary_category)}`}>
              {paper.primary_category}
            </span>
          )}
          {paper.published_date && (
            <span className="text-xs text-white/30 font-mono">
              {paper.published_date.slice(0, 7)}
            </span>
          )}
        </div>
        <span className="text-xs text-white/20 font-mono flex-shrink-0">
          #{index + 1}
        </span>
      </div>

      <h3 className="text-white font-medium text-sm leading-snug mb-2 group-hover:text-indigo-300 transition-colors line-clamp-2">
        {paper.title}
      </h3>

      <p className="text-white/40 text-xs mb-3 font-mono truncate">
        {authors || 'Unknown authors'}
      </p>

      <p className="text-white/60 text-xs leading-relaxed line-clamp-3">
        {paper.abstract}
      </p>

      <div className="flex items-center justify-between mt-4 pt-3 border-t border-white/5">
        <div className="flex gap-3">
          <span
            onClick={e => { e.stopPropagation(); window.open(paper.arxiv_url, '_blank') }}
            className="text-xs text-indigo-400 hover:text-indigo-300 font-mono cursor-pointer"
          >
            arXiv ↗
          </span>
          <span
            onClick={e => { e.stopPropagation(); window.open(paper.pdf_url, '_blank') }}
            className="text-xs text-white/30 hover:text-white/60 font-mono cursor-pointer"
          >
            PDF ↗
          </span>
        </div>
        <span className="text-xs text-white/20 font-mono">
          score: {paper.score?.toFixed(3)}
        </span>
      </div>
    </div>
  )
}