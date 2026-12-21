import { Suspense, useState } from 'react'
import { LayoutDashboard, BarChart, TrendingUp, ShieldAlert, Clock, Settings } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useMarketData } from '@/contexts/MarketDataContext'

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/market-overview', label: 'Visão do Mercado', icon: BarChart },
  { path: '/opportunity-ranking', label: 'Ranking de Oportunidades', icon: TrendingUp },
  { path: '/strategy-explorer', label: 'Explorador de Estratégias', icon: ShieldAlert },
  { path: '/portfolio-manager', label: 'Carteira', icon: Clock },
  { path: '/investment-simulator', label: 'Simulador de Investimentos', icon: Settings },
  { path: '/alerts', label: 'Alertas', icon: Clock },
  { path: '/data-status', label: 'Status dos Dados', icon: ShieldAlert },
]

export default function Dashboard() {
  const { connected, lastUpdate } = useMarketData()
  const [activePath, setActivePath] = useState('/')

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Luminor Quant Intelligence</h1>
          <p className="text-muted-foreground">Laboratório de Pesquisa Quantitativo — B3</p>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <div
            className={`flex items-center gap-2 px-3 py-1 rounded-full ${
              connected ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' : 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200'
            }`}
          >
            <span className="w-1.5 h-1.5 rounded-full bg-current animate-pulse" />
            {connected ? 'Conectado' : 'Desconectado'}
          </div>
          {lastUpdate && (
            <span>Última atualização: {new Date(lastUpdate).toLocaleString('pt-BR')}</span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {navItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            onClick={() => setActivePath(item.path)}
            className={`group relative p-6 rounded-xl border border-border bg-card hover:bg-accent transition-colors cursor-pointer ${
              activePath === item.path ? 'border-primary bg-primary/5' : ''
            }`}
          >
            <div className="flex items-center gap-3">
              <item.icon className={`w-6 h-6 ${activePath === item.path ? 'text-primary' : 'text-muted-foreground'}`} />
              <span className={activePath === item.path ? 'font-medium text-primary' : 'font-medium text-foreground'}>
                {item.label}
              </span>
            </div>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="col-span-1 lg:col-span-2">
          <Suspense fallback={<div className="h-64 bg-card rounded-xl border border-border animate-pulse" />}>
            <MarketChart />
          </Suspense>
        </div>
        <div className="col-span-1 lg:col-span-1">
          <Suspense fallback={<div className="h-64 bg-card rounded-xl border border-border animate-pulse" />}>
            <TopOpportunities />
          </Suspense>
        </div>
      </div>
    </div>
  )
}

function MarketChart() {
  return (
    <div className="rounded-xl border border-border bg-card p-6">
      <h2 className="text-sm font-semibold mb-4">Ibovespa — Últimos 30 dias</h2>
      <div className="h-80 w-full flex items-center justify-center text-muted-foreground">
        Gráfico de candles (dados da engine)
      </div>
    </div>
  )
}

function TopOpportunities() {
  return (
    <div className="rounded-xl border border-border bg-card p-6">
      <h2 className="text-sm font-semibold mb-4">Melhores Oportunidades</h2>
      <div className="space-y-3">
        {['ITUB4', 'WEGE3', 'VALE3', 'PETR4'].map((ticker) => (
          <div key={ticker} className="flex justify-between items-center py-2 border-b border-border/50 last:border-0">
            <span className="font-medium">{ticker}</span>
            <span className="text-right">
              <span className="text-green-600 font-semibold">+2,3%</span>
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
