# React + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend using TypeScript with type-aware lint rules enabled. Check out the [TS template](https://github.com/vitejs/vite/tree/main/packages/create-vite/template-react-ts) for information on how to integrate TypeScript and [`typescript-eslint`](https://typescript-eslint.io) in your project.



## Adding expandable/collapsible result source below LLM response

```jsx
// src/components/AssistantMessage.jsx
import { useState } from 'react'

function AssistantMessage({ answer, sources }) {
  const [expanded, setExpanded] = useState(true)

  return (
    <div className="assistant">
      <div className="answer-text">{answer}</div>

      {sources && sources.length > 0 && (
        <div className="sources-section">
          <button className="sources-toggle" onClick={() => setExpanded(!expanded)}>
            {expanded ? '▾' : '▸'} Sources ({sources.length})
          </button>

          {expanded && (
            <div className="sources-list">
              {sources.map((r, j) => (
                <div key={j} className="source-card">
                  <div className="source-top">
                    <span className="source-title">{r.title}</span>
                    <span className="source-score">score {r.cross_encoder_score.toFixed(3)}</span>
                  </div>
                  <div className="source-crumb">
                    {[r.source, r.title, r.section].filter(Boolean).join(' › ')}
                  </div>
                  <div className="source-text">
                    {r.text.slice(0, 400)}{r.text.length > 400 ? '…' : ''}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}

export default AssistantMessage

```
```jsx
import AssistantMessage from './components/AssistantMessage'

// inside the messages.map():
if (msg.role === 'assistant') {
  return <AssistantMessage key={i} answer={msg.answer} sources={msg.sources} />
}
```

```css
.answer-text {
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.sources-section {
  margin-top: 14px;
  border-top: 1px solid var(--line);
  padding-top: 10px;
}

.sources-toggle {
  background: none;
  border: none;
  color: var(--sub);
  font-size: 12px;
  cursor: pointer;
  padding: 0;
  display: flex;
  align-items: center;
  gap: 5px;
}

.sources-toggle:hover {
  color: var(--accent);
}

.sources-list {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
```


# Commands to stsrtup

Backend

```shell
cd .\backend\
chroma run  chroma/config.yaml
uvicorn src.api.main:app --reload

```

Frontend

```shell
npm run dev

```

# Actual RAG with LLM model

```python
# src/rag/assistant.py
import ollama
from src.search.query import semantic_search

OLLAMA_MODEL = "llama3.1:8b"

def build_context(results):
    """Turn retrieved chunks into a single context block for the prompt."""
    blocks = []
    for r in results:
        blocks.append(f"[Source: {r['title']} — {r['section']}]\n{r['text']}")
    return "\n\n---\n\n".join(blocks)


def build_prompt(question, context):
    return f"""Answer the question using ONLY the context below. If the context doesn't contain enough information to answer, say so clearly rather than guessing.

Context:
{context}

Question: {question}

Answer:"""


def answer_question(question, vuln_type=None, content_type=None, top_k=5):
    results = semantic_search(question, vuln_type=vuln_type, content_type=content_type, top_k=top_k)

    if not results:
        return {
            "answer": "I couldn't find anything in the knowledge base relevant to this question.",
            "sources": [],
        }

    context = build_context(results)
    prompt = build_prompt(question, context)

    response = ollama.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )

    return {
        "answer": response["message"]["content"],
        "sources": results,
    }

```