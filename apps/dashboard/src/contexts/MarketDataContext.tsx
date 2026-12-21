import { createContext, useContext, useEffect, useState, ReactNode } from 'react'

interface MarketDataState {
  connected: boolean
  lastUpdate: string | null
  setConnectionStatus: (connected: boolean) => void
}

const MarketDataContext = createContext<MarketDataState | undefined>(undefined)

export function MarketDataProvider({ children }: { children: ReactNode }) {
  const [connected, setConnected] = useState(false)
  const [lastUpdate, setLastUpdate] = useState<string | null>(null)

  useEffect(() => {
    const wsUrl = (import.meta as { env?: { VITE_WS_URL?: string } }).env?.VITE_WS_URL || 'ws://localhost:8000/ws'
    let ws: WebSocket | null = null

    function connect() {
      try {
        ws = new WebSocket(wsUrl)
        ws.onopen = () => {
          setConnected(true)
          setLastUpdate(new Date().toISOString())
        }
        ws.onclose = () => {
          setConnected(false)
          ws = null
        }
        ws.onmessage = () => {
          setLastUpdate(new Date().toISOString())
        }
      } catch {
        setConnected(false)
      }
    }

    connect()

    return () => {
      ws?.close()
    }
  }, [])

  return (
    <MarketDataContext.Provider value={{ connected, lastUpdate, setConnectionStatus: setConnected }}>
      {children}
    </MarketDataContext.Provider>
  )
}

export function useMarketData() {
  const context = useContext(MarketDataContext)
  if (!context) {
    throw new Error('useMarketData must be used within a MarketDataProvider')
  }
  return context
}
