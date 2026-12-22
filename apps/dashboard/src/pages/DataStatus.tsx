// Status dos Dados (P17) — consome API real: /health, /api/status.

import { useEffect, useState } from 'react'
import { ShieldCheck, Database, Zap, Clock } from 'lucide-react'
import { getHealth, getStatus } from '@/services/api'
import { Badge } from '@/components/ui/badge'

export default function DataStatus() {
  const [health, setHealth] = useState<{ status: string; service: string; version: string; engines: Record<string, string> } | null>(null)
  const [status, setStatus] = useState<{ status: string } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const [h, s] = await Promise.all([getHealth(), getStatus()])
        if (!cancelled) {
          setHealth({ status: h.status, service: h.service, version: h.version, engines: h.engines })
          setStatus(s)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar status dos dados')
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
      <div className="p-6">
        <h1 className="text-2xl font-bold">Status dos Dados</h1>
        <p className="text-muted-foreground">Carregando…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar status</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Status dos Dados</h1>
          <p className="text-muted-foreground">
            Integridade dos motores e conectividade com o backend
          </p>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <div
            className={`flex items-center gap-2 px-3 py-1 rounded-full ${
              health?.status === 'ok' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' : 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200'
            }`}
          >
            <ShieldCheck className="w-4 h-4" />
            {health?.status === 'ok' ? 'Operacional' : 'Degradado'}
          </div>
          {health && (
            <span className="text-muted-foreground">
              {health.service} v{health.version}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Serviço</div>
          <div className="text-xl font-bold">{health?.service}</div>
          <div className="text-xs text-muted-foreground mt-1">v{health?.version}</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Status da API</div>
          <div className="text-xl font-bold">{status?.status ?? health?.status}</div>
          <div className="text-xs text-muted-foreground mt-1">Conectividade verificada</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Motores</div>
          <div className="text-xl font-bold">{Object.keys(health?.engines ?? {}).length}</div>
          <div className="text-xs text-muted-foreground mt-1">reportando status</div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Motores do Sistema</h2>
        <div className="overflow-x-auto">
          <div className="min-w-full">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-xs text-muted-foreground uppercase border-b border-border/50">
                  <th className="pb-3 pl-4">Motor</th>
                  <th className="pb-3 pr-4 text-right">Status</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(health?.engines ?? {}).map(([nome, stat]) => (
                  <tr key={nome} className="border-b border-border/50 hover:bg-accent/50 transition-colors">
                    <td className="py-3 pl-4 text-sm">{nome}</td>
                    <td className="py-3 pr-4 text-sm text-right">
                      <Badge variant="default" className="text-xs">
                        {stat}
                      </Badge>
                    </td>
                  </tr>
                ))}
                {Object.keys(health?.engines ?? {}).length === 0 && (
                  <tr>
                    <td colSpan={2} className="py-4 text-center text-sm text-muted-foreground">
                      Nenhum motor reportado
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Pontos de Verificação</h2>
        <ul className="space-y-3 text-sm text-muted-foreground">
          <li>
            <ShieldCheck className="w-4 h-4 inline mr-2 text-green-500" />
            API FastAPI respondendo em <code className="font-mono text-xs">/health</code>
          </li>
          <li>
            <ShieldCheck className="w-4 h-4 inline mr-2 text-green-500" />
            Status geral em <code className="font-mono text-xs">/api/status</code>
          </li>
          <li>
            <Database className="w-4 h-4 inline mr-2 text-muted-foreground" />
            Knowledge Engine (P9) com persistência SQLAlchemy
          </li>
          <li>
            <Zap className="w-4 h-4 inline mr-2 text-muted-foreground" />
            Motor de Execução (P15) — única fonte de verdade para execução e contabilidade
          </li>
          <li>
            <Clock className="w-4 h-4 inline mr-2 text-muted-foreground" />
            Sem dados fictícios; dados reais da B3 quando disponíveis
          </li>
        </ul>
      </div>
    </div>
  )
}
