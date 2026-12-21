export const environment = {
  apiUrl: (import.meta as { env?: { VITE_API_URL?: string } }).env?.VITE_API_URL || 'http://localhost:8000',
  wsUrl: (import.meta as { env?: { VITE_WS_URL?: string } }).env?.VITE_WS_URL || 'ws://localhost:8000/ws',
  appName: 'Luminor Quant Intelligence',
  version: '0.1.0',
}
