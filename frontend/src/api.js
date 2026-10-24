// src/api.js

const API_BASE = 'http://127.0.0.1:8001'

export async function searchKnowledgeBase({ query, vulnType, contentType, topK }) {
  const response = await fetch(`${API_BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      query,
      top_k: topK,
      vuln_type: vulnType || null,
      content_type: contentType || null,
    }),
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`Search failed (${response.status}): ${errorText}`)
  }

  return response.json()
}