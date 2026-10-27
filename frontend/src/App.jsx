import { useState } from 'react'
import { searchKnowledgeBase } from './api'
import './App.css'

function App() {
  const [query, setQuery] = useState('')
  const [vulnType, setVulnType] = useState('')
  const [contentType, setContentType] = useState('')
  const [topK, setTopK] = useState(5)
  const [messages, setMessages] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [mode, setMode] = useState('ask')

  async function handleSearch() {
    const trimmedQuery = query.trim()
    if (!trimmedQuery) return

    setIsLoading(true)
    setMessages((prev) => [...prev, { role: 'user', text: trimmedQuery }])

    try {
      if(mode=='search'){
        const data = await searchKnowledgeBase({
        query: trimmedQuery,
        vulnType,
        contentType,
        topK,
      })
      setMessages((prev) => [...prev, { role: 'assistant', results: data.results }])
      }

      else if(mode == 'ask'){
        const data = await askLLM({
        query: trimmedQuery,
        vulnType,
        contentType,
        topK,
      })
      setMessages((prev) => [...prev, { role: 'assistant', answer: data.answer, sources: data.sources }])
      }
      
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'error', text: err.message }])
    } finally {
      setIsLoading(false)
      setQuery('')
    }
  }

  return (
    <div className="shell">
      <header>
        <div className="mark">EDITH <span>personal security research assistant</span></div>
      </header>

      <div className="layout">
        <aside>
          <div className="field">
            <label>Vulnerability type</label>
            <select value={vulnType} onChange={(e) => setVulnType(e.target.value)}>
              <option value="">All types</option>
              <option value="file upload vulnerability">File upload</option>
              <option value="sql injection">SQL injection</option>
              <option value="remote code execution">Remote code execution</option>
              <option value="buffer overflow">Buffer Overflow</option>
            </select>
          </div>

          <div className="field">
            <label>Content type</label>
            <select value={contentType} onChange={(e) => setContentType(e.target.value)}>
              <option value="">All sources</option>
              <option value="reference">Reference</option>
              <option value="personal notes">Personal notes</option>
            </select>
          </div>

          <div className="field">
            <label>Results</label>
            <select value={topK} onChange={(e) => setTopK(Number(e.target.value))}>
              <option value={5}>Top 5</option>
              <option value={10}>Top 10</option>
              <option value={20}>Top 20</option>
            </select>
          </div>
        </aside>

        <main>
          <div className="messages">
            {messages.length === 0 && <div className="state">Enter a query to search.</div>}

            {messages.map((msg, i) => {
              if (msg.role === 'user') return <div key={i} className="user">{msg.text}</div>
              if (msg.role === 'error') return <div key={i} className="state">{msg.text}</div>
              return (
                <div key={i} className="assistant">
                  {msg.results.length === 0 && <div>No results found.</div>}
                  {msg.results.map((r, j) => (
                    <div key={j} className="source-card">
                      <div className="source-text">{r.text.slice(0, 400)}{r.text.length > 400 ? '…' : ''}</div>
                    </div>
                  ))}
                </div>
              )
            })}
          </div>

          <div className="queryrow">
            <div className="mode-toggle">
              <button className={mode === 'ask' ? 'active' : ''} onClick={() => setMode('ask')}>Ask</button>
              <button className={mode === 'search' ? 'active' : ''} onClick={() => setMode('search')}>Search</button>
            </div>
            <input
              type="text"
              placeholder="Search your knowledge base…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {e.key === 'Enter'; handleSearch() }}
              disabled={isLoading}
            />
            <button onClick={handleSearch} disabled={isLoading}>
              {isLoading ? 'Searching…' : 'Search'}
            </button>
          </div>
        </main>
      </div>
    </div>
  )
}

export default App