export interface MarketStatus {
  provider: string
  lastUpdate: string | null
  connectionStatus: 'connected' | 'disconnected' | 'delayed'
  delayMs: number | null
  dataIntegrity: 'ok' | 'warning' | 'error'
}

export interface Opportunity {
  ticker: string
  name: string
  sector: string
  score: number
  probability: number
  expectedReturn: number
  risk: number
  status: 'buy' | 'buy_pending' | 'wait' | 'hold' | 'reduce' | 'sell' | 'avoid'
  horizon: 'intraday' | 'short' | 'medium' | 'long'
  strategy: string
  entryPrice: number | null
  targetPrice: number | null
  stopPrice: number | null
}

export interface StockAnalysis {
  ticker: string
  currentPrice: number
  dailyChange: number
  volume: number
  regime: 'uptrend' | 'downtrend' | 'sideways' | 'high_volatility' | 'low_volatility' | 'transition' | 'stress' | 'recovery'
  indicators: Record<string, number>
  strategies: string[]
  probabilities: {
    upside: number
    downside: number
  }
  expectedReturn: number
  riskReturn: number
  entryPrice: number | null
  targetPrice: number | null
  stopPrice: number | null
  historicalSignals: Array<{
    date: string
    type: 'buy' | 'sell'
    return: number
  }>
}

export interface PortfolioPosition {
  ticker: string
  quantity: number
  avgPrice: number
  currentPrice: number
  pnl: number
  pnlPercent: number
  sector: string
}
