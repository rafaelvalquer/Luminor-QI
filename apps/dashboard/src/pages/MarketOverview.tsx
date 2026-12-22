// Visão Geral do Mercado (P17) — consome API real: strategies, health.

import { useEffect, useState } from 'react'
import { Activity } from 'lucide-react'
import { useMarketData } from '@/contexts/MarketDataContext'
import { getHealth, listStrategies } from '@/services/api'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

export default function MarketOverview() {
  const { connected, lastUpdate } = useMarketData()
  const [health, setHealth] = useState<{ status: string; engines: Record<string, string> } | null>(null)
  const [strategies, setStrategies] = useState<Array<{ nome: string; tipo: string; ativa: boolean; estado_homologacao: string }>>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const [h, strats] = await Promise.all([getHealth(), listStrategies()])
        if (!cancelled) {
          setHealth({ status: h.status, engines: h.engines })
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
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar visão de mercado')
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
        <h1 className="text-2xl font-bold">Visão Geral do Mercado — B3</h1>
        <p className="text-muted-foreground">Carregando…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar a visão de mercado</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  const ativas = strategies.filter((s) => s.ativa).length
  const total = strategies.length

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Visão Geral do Mercado — B3</h1>
          <p className="text-muted-foreground">
            Estratégias, motores e integridade dos dados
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
          {lastUpdate && (
            <span className="text-muted-foreground">
              Última atualização: {new Date(lastUpdate).toLocaleString('pt-BR')}
            </span>
          )}
        </div>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Estratégias registradas</div>
          <div className="text-2xl font-bold">{total}</div>
          <div className="text-xs text-muted-foreground mt-1">{ativas} ativas</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Status do sistema</div>
          <div className="text-2xl font-bold">{health?.status}</div>
          <div className="text-xs text-muted-foreground mt-1">{Object.keys(health?.engines ?? {}).length} motores</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Integridade</div>
          <div className="text-2xl font-bold">{connected ? 'OK' : 'INDISPONÍVEL'}</div>
          <div className="text-xs text-muted-foreground mt-1">
            {connected ? 'Dados acessíveis via API' : 'Sem conexão com o backend'}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-border bg-card p-6">
          <div className="flex justify-between items-end mb-4">
            <div>
              <h2 className="text-sm font-semibold">Estratégias por Tipo</h2>
              <p className="text-sm text-muted-foreground">Registradas no Knowledge Engine</p>
            </div>
            <span className="text-xs font-medium">{total} estratégias</span>
          </div>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Nome</TableHead>
                  <TableHead className="text-right">Tipo</TableHead>
                  <TableHead className="text-center">Ativa</TableHead>
                  <TableHead className="text-left">Homologação</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {strategies.length === 0 ? (
                  <TableRow>
                    <td colSpan={4} className="text-center text-muted-foreground py-4">
                      Nenhuma estratégia registrada
</td>
                  </TableRow>
                ) : (
                  strategies.map((s) => (
                    <TableRow key={`${s.nome}-${s.tipo}`}>
                      <TableCell className="font-medium">{s.nome}</TableCell>
                      <TableCell className="text-right text-sm text-muted-foreground">{s.tipo}</TableCell>
                      <TableCell className="text-center">
                        <Badge variant={s.ativa ? 'default' : 'secondary'}>{s.ativa ? 'Sim' : 'Não'}</Badge>
                      </TableCell>
                      <TableCell className="text-left">
                        <Badge variant="outline" className="text-xs">
                          {s.estado_homologacao}
                        </Badge>
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-6">
          <div className="flex justify-between items-end mb-4">
            <div>
              <h2 className="text-sm font-semibold">Motores do Sistema</h2>
              <p className="text-sm text-muted-foreground">Status de cada engine</p>
            </div>
          </div>
          <div className="space-y-2">
            {Object.entries(health?.engines ?? {}).map(([nome, status]) => (
              <div key={nome} className="flex justify-between items-center p-3 rounded border border-border/50 bg-card/50">
                <div className="flex items-center gap-2">
                  <Activity className="w-4 h-4 text-muted-foreground" />
                  <span className="text-sm text-foreground">{nome}</span>
                </div>
                <Badge variant="default" className="text-xs">
                  {status}
                </Badge>
              </div>
            ))}
            {Object.keys(health?.engines ?? {}).length === 0 && (
              <div className="p-3 rounded border border-border/50 text-center text-sm text-muted-foreground">
                Nenhum motor reportado
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Legenda de Status</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-3 rounded border border-border/50">
            <div className="flex items-center gap-2 mb-1">
              <span className="w-2 h-2 rounded-full bg-green-500" />
              <span className="text-xs font-medium text-green-700">OK / Ativo</span>
            </div>
            <p className="text-xs text-muted-foreground">Motor ou estratégia operando normalmente.</p>
          </div>
          <div className="p-3 rounded border border-border/50">
            <div className="flex items-center gap-2 mb-1">
              <span className="w-2 h-2 rounded-full bg-amber-500" />
              <span className="text-xs font-medium text-amber-700">Pendente</span>
            </div>
            <p className="text-xs text-muted-foreground">Aguardando validação ou homologação.</p>
          </div>
          <div className="p-3 rounded border border-border/50">
            <div className="flex items-center gap-2 mb-1">
              <span className="w-2 h-2 rounded-full bg-red-500" />
              <span className="text-xs font-medium text-red-700">Desativado</span>
            </div>
            <p className="text-xs text-muted-foreground">Estratégia desativada ou indisponível.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
