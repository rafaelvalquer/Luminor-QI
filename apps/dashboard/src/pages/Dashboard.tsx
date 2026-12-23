// Dashboard principal (P17) — consome API real: health, opportunities, strategies.

import { useEffect, useState } from 'react'
import {
  LayoutDashboard,
  BarChart,
  TrendingUp,
  ShieldAlert,
  Clock,
  Settings,
  Activity,
  Zap,
  LogOut,
} from 'lucide-react'
import { useLocation, NavLink } from 'react-router-dom'
import { useMarketData } from '@/contexts/MarketDataContext'
import { useAuth } from '@/contexts/AuthContext'
import { getHealth, listOpportunities, listStrategies, HealthDetailed } from '@/services/api'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const navItems = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/market-overview', label: 'Visão do Mercado', icon: BarChart },
  { path: '/opportunity-ranking', label: 'Ranking de Oportunidades', icon: TrendingUp },
  { path: '/stock-analysis/ITUB4', label: 'Análise ITUB4', icon: Activity },
  { path: '/strategy-explorer', label: 'Explorador de Estratégias', icon: ShieldAlert },
  { path: '/portfolio-manager', label: 'Carteira', icon: Clock },
  { path: '/investment-simulator', label: 'Simulador de Investimentos', icon: Settings },
  { path: '/alerts', label: 'Alertas', icon: Zap },
  { path: '/data-status', label: 'Status dos Dados', icon: ShieldAlert },
]

export default function Dashboard() {
  const { connected, lastUpdate } = useMarketData()
  const { user, logout } = useAuth()
  const location = useLocation()
  const [health, setHealth] = useState<HealthDetailed | null>(null)
  const [opportunities, setOpportunities] = useState<{ ticker: string; nome: string; score: number; status: string }[]>([])
  const [strategies, setStrategies] = useState<{ nome: string; tipo: string; ativa: boolean; estado_homologacao: string }[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const [h, ops, strats] = await Promise.all([getHealth(), listOpportunities(), listStrategies()])
        if (!cancelled) {
          setHealth(h)
          setOpportunities(
            ops.map((o) => ({
              ticker: o.ticker,
              nome: o.nome,
              score: o.score,
              status: o.status,
            }))
          )
          setStrategies(
            strats.map((s) => ({
              nome: s.nome,
              tipo: s.tipo,
              ativa: s.ativa,
              estado_homologacao: s.estado_homologacao,
            }))
          )
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar dados')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    carregar()
    return () => {
      cancelled = true
    }
  }, [])

  if (loading) {
    return (
      <div className="space-y-6 p-6">
        <h1 className="text-2xl font-bold">Luminor Quant Intelligence</h1>
        <p className="text-muted-foreground">Carregando dados…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar o dashboard</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Luminor Quant Intelligence</h1>
          <p className="text-muted-foreground">
            Laboratório de Pesquisa Quantitativo — B3
          </p>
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
          {health && (
            <span className="text-muted-foreground">
              {health.service} v{health.version} · {health.status}
            </span>
          )}
          {lastUpdate && (
            <span className="text-muted-foreground">
              Última atualização: {new Date(lastUpdate).toLocaleString('pt-BR')}
            </span>
          )}
          <button
            onClick={() => {
              logout()
              window.location.href = '/login'
            }}
            className="flex items-center gap-1 px-3 py-1.5 text-sm text-foreground hover:bg-accent rounded-md transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span className="hidden sm:inline">Sair ({user?.username})</span>
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Estratégias</div>
          <div className="text-2xl font-bold">{strategies.length}</div>
          <div className="text-xs text-muted-foreground mt-1">
            {strategies.filter((s) => s.ativa).length} ativas
          </div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Oportunidades</div>
          <div className="text-2xl font-bold">{opportunities.length}</div>
          <div className="text-xs text-muted-foreground mt-1">
            {opportunities.filter((o) => o.status === 'buy').length} sinais de compra
          </div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Conexão</div>
          <div className="text-2xl font-bold">{connected ? 'OK' : 'OFF'}</div>
          <div className="text-xs text-muted-foreground mt-1">{health?.status}</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Motores</div>
          <div className="text-2xl font-bold">{Object.keys(health?.engines ?? {}).length}</div>
          <div className="text-xs text-muted-foreground mt-1">execution · knowledge · strategies</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-xl border border-border bg-card p-6">
          <div className="flex justify-between items-end mb-4">
            <h2 className="text-sm font-semibold">Navegação rápida</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  `p-4 rounded-xl border border-border bg-card hover:bg-accent transition-colors cursor-pointer flex items-center gap-3 ${
                    isActive ? 'border-primary bg-primary/5' : ''
                  }`
                }
              >
                <item.icon className={`w-5 h-5 ${item.path === location.pathname ? 'text-primary' : 'text-muted-foreground'}`} />
                <span className={`text-sm font-medium ${item.path === location.pathname ? 'text-primary' : 'text-foreground'}`}>
                  {item.label}
                </span>
              </NavLink>
            ))}
          </div>
        </div>

        <div className="lg:col-span-1 rounded-xl border border-border bg-card p-6">
          <h2 className="text-sm font-semibold mb-4">Motores do sistema</h2>
          <ul className="space-y-2 text-sm">
            {Object.entries(health?.engines ?? {}).map(([nome, status]) => (
              <li key={nome} className="flex justify-between items-center p-2 rounded border border-border/50">
                <span className="text-muted-foreground">{nome}</span>
                <Badge variant="default" className="text-xs">
                  {status}
                </Badge>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {opportunities.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-6">
          <h2 className="text-sm font-semibold mb-4">Top Oportunidades</h2>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Ativo</TableHead>
                  <TableHead className="text-right">Nome</TableHead>
                  <TableHead className="text-center">Score</TableHead>
                  <TableHead className="text-center">Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {opportunities.map((o) => (
                  <TableRow key={o.ticker}>
                    <TableCell className="font-medium">{o.ticker}</TableCell>
                    <TableCell className="text-right text-sm text-muted-foreground">{o.nome}</TableCell>
                    <TableCell className="text-center">{o.score}</TableCell>
                    <TableCell className="text-center">
                      <Badge variant={o.status === 'buy' ? 'default' : 'secondary'}>{o.status}</Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </div>
      )}
    </div>
  )
}
