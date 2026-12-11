export interface StreamHandlers {
  onChunk: (chunk: string) => void
  onEnd: (status: string) => void
  onError?: () => void
}

export function openJobStream(id: string, offset: number, handlers: StreamHandlers): () => void {
  const source = new EventSource(`/api/jobs/${encodeURIComponent(id)}/logs?offset=${offset}`)
  let closed = false

  const close = () => {
    if (!closed) {
      closed = true
      source.close()
    }
  }

  source.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as { chunk?: string }
      if (data.chunk) handlers.onChunk(data.chunk)
    } catch {
      // Ignore incomplete frames from the local stream.
    }
  }

  source.addEventListener('end', (event) => {
    try {
      const data = JSON.parse((event as MessageEvent).data) as { status?: string }
      handlers.onEnd(data.status || 'unknown')
    } finally {
      close()
    }
  })

  source.onerror = () => {
    if (!closed) {
      close()
      handlers.onError?.()
    }
  }

  return close
}
