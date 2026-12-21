export const MARKET_STATUS = {
  CONNECTED: 'connected',
  DISCONNECTED: 'disconnected',
  DELAYED: 'delayed',
} as const

export const OPPORTUNITY_STATUS = {
  BUY: 'buy',
  BUY_PENDING: 'buy_pending',
  WAIT: 'wait',
  HOLD: 'hold',
  REDUCE: 'reduce',
  SELL: 'sell',
  AVOID: 'avoid',
} as const

export const HORIZONS = {
  INTRADAY: 'intraday',
  SHORT: 'short',
  MEDIUM: 'medium',
  LONG: 'long',
} as const

export const REGIMES = {
  UPTREND: 'uptrend',
  DOWNTREND: 'downtrend',
  SIDEWAYS: 'sideways',
  HIGH_VOLATILITY: 'high_volatility',
  LOW_VOLATILITY: 'low_volatility',
  TRANSITION: 'transition',
  STRESS: 'stress',
  RECOVERY: 'recovery',
} as const
