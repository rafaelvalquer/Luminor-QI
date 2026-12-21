import axios from 'axios'

const API_BASE_URL = (import.meta as { env?: { VITE_API_URL?: string } }).env?.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message)
    return Promise.reject(error)
  },
)

export async function getHealth() {
  const { data } = await api.get('/health')
  return data
}

export async function getOpportunities() {
  const { data } = await api.get('/api/opportunities')
  return data
}

export async function getStockAnalysis(ticker: string) {
  const { data } = await api.get(`/api/stocks/${ticker}`)
  return data
}
