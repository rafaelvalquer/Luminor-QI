// Cliente HTTP da API do Luminor Quant Lab (P17).
// Consome os endpoints expostos por `apps/api/routes.py` (prefixo `/api`).
// Todos os retornos são tipados com base nos modelos de resposta da API.
// Integra autenticação JWT (P18): injeta Bearer token em requisições autenticadas.

import axios, { type AxiosInstance, type AxiosError } from 'axios'

const API_BASE_URL = (import.meta as { env?: { VITE_API_URL?: string } }).env?.VITE_API_URL || 'http://localhost:8000'

export const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// Interceptor de requisição: injeta Bearer token quando houver sessão ativa
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('luminor_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const status = error.response?.status
    const data = error.response?.data as { detail?: string } | undefined
    const detail = data?.detail || error.message
    console.error(`API Error [${status}]:`, detail)
    return Promise.reject(new Error(`API error ${status}: ${detail}`))
  },
)

// Tipos de resposta (espelham os modelos Pydantic da API)

export interface HealthDetailed {
  status: string
  service: string
  version: string
  engines: Record<string, string>
}

export interface BacktestRequest {
  candles: CandleIn[]
  strategy?: string
  params?: Record<string, unknown>
  capital_inicial?: number
  taxa_corretagem?: number
  taxa_emolumentos?: number
  slippage?: number
  desfase_execucao?: number
  stop_pct?: number
  alvo_pct?: number
  fator_alocacao?: number
}

export interface CandleIn {
  ts: string
  open: number
  high: number
  low: number
  close: number
  volume?: number
}

export interface TradeOut {
  trade_id: string
  ticker: string
  lado_entrada: string
  preco_entrada: number
  preco_saida: number | null
  quantidade: number
  custo_entrada: number
  custo_saida: number
  pnl_realizado: number | null
  timestamp_entrada: unknown
  timestamp_saida: unknown | null
  motivo_saida: string
}

export interface BacktestResponse {
  capital_inicial: number
  caixa_final: number
  patrimonio_final: number
  lucro_total: number
  lucro_pct: number
  max_drawdown: number
  total_custos: number
  num_operacoes: number
  win_rate: number
  profit_factor: number
  payoff: number
  expectancia: number
  sharpe: number | null
  sortino: number | null
  calmar: number | null
  patrimonio_serie: number[]
  trades: TradeOut[]
  reconciliado: boolean
}

export interface OpportunityOut {
  ticker: string
  nome: string
  setor: string
  score: number
  probabilidade: number
  retorno_esperado: number
  risco: number
  status: string
  horizonte: string
  estrategia: string
  preco_entrada: number | null
  preco_alvo: number | null
  preco_stop: number | null
}

export interface StrategySummary {
  strategy_id: string
  nome: string
  tipo: string
  ativo: string | null
  setor: string | null
  versao_atual: number
  ativa: boolean
  estado_homologacao: string
}

export interface StockAnalysisDetail {
  ticker: string
  estrategias: Array<{
    nome: string
    tipo: string
    ativa: boolean
    estado_homologacao: string
    versao_atual: number
    ultima_versao?: {
      id: string
      versao: number
      metricas: Record<string, number>
      origem: string
      data_criacao: string
    }
  }>
}

// Funções de API

export async function getHealth(): Promise<HealthDetailed> {
  const { data } = await api.get<HealthDetailed>('/health')
  return data
}

export async function getStatus(): Promise<{ status: string }> {
  const { data } = await api.get<{ status: string }>('/api/status')
  return data
}

export async function listOpportunities(): Promise<OpportunityOut[]> {
  const { data } = await api.get<OpportunityOut[]>('/api/opportunities')
  return data
}

export async function listStrategies(): Promise<StrategySummary[]> {
  const { data } = await api.get<StrategySummary[]>('/api/strategies')
  return data
}

export async function listAvailableStrategies(): Promise<string[]> {
  const { data } = await api.get<string[]>('/api/strategies/available')
  return data
}

export async function runBacktest(req: BacktestRequest): Promise<BacktestResponse> {
  const { data } = await api.post<BacktestResponse>('/api/backtest', req)
  return data
}

export async function getStockAnalysis(ticker: string): Promise<StockAnalysisDetail> {
  const { data } = await api.get<StockAnalysisDetail>(`/api/stocks/${encodeURIComponent(ticker)}`)
  return data
}

// ---------------------------------------------------------------------------
// Autenticação (P18)
// ---------------------------------------------------------------------------

export interface LoginRequest {
  username: string
  password: string
}

export interface UserOut {
  id: string
  username: string
  email: string
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: UserOut
}

export async function login(username: string, password: string): Promise<TokenResponse> {
  const { data } = await api.post<TokenResponse>('/api/auth/login', { username, password })
  return data
}

export async function register(
  username: string,
  email: string,
  password: string,
  role: string,
): Promise<UserOut> {
  const { data } = await api.post<UserOut>('/api/auth/register', {
    username,
    email,
    password,
    role,
  })
  return data
}

export async function getMe(): Promise<UserOut> {
  const { data } = await api.get<UserOut>('/api/auth/me')
  return data
}

export async function listUsers(): Promise<UserOut[]> {
  const { data } = await api.get<UserOut[]>('/api/auth/users')
  return data
}

export default api
