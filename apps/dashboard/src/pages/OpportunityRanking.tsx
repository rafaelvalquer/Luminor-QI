// Ranking de Oportunidades (P17) — consome API real: /api/opportunities.

import { useEffect, useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { ChevronRight } from 'lucide-react'
import { listOpportunities, OpportunityOut } from '@/services/api'

const statusLabel: Record<string, string> = {
  buy: 'Compra',
  buy_pending: 'Compra Pendente',
  wait: 'Aguardar',
  hold: 'Manter',
  reduce: 'Reduzir',
  sell: 'Venda',
  avoid: 'Evitar',
}

export default function OpportunityRanking() {
  const [opportunities, setOpportunities] = useState<OpportunityOut[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<string>('all')

  useEffect(() => {
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const data = await listOpportunities()
        if (!cancelled) {
          setOpportunities(data)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar oportunidades')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    carregar()
    return () => {
      cancelled = true
    }
  }, [])

  const filtradas = filter === 'all' ? opportunities : opportunities.filter((o) => o.horizonte === filter)

  if (loading) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold">Ranking de Oportunidades</h1>
        <p className="text-muted-foreground">Carregando…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar oportunidades</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Ranking de Oportunidades</h1>
          <p className="text-muted-foreground">
            Oportunidades com base em estratégias registradas no Knowledge Engine
          </p>
        </div>
        <div className="flex gap-2">
          {['all', 'intraday', 'short', 'medium', 'long'].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 rounded-md text-sm border transition-colors ${
                filter === f ? 'bg-primary text-primary-foreground border-primary' : 'bg-secondary text-secondary-foreground border-border'
              }`}
            >
              {f === 'all' ? 'Todos' : f.charAt(0).toUpperCase() + f.slice(1)}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-20">Ativo</TableHead>
                <TableHead>Nome</TableHead>
                <TableHead className="w-32 text-right">Setor</TableHead>
                <TableHead className="w-16 text-center">Score</TableHead>
                <TableHead className="w-20 text-center">Prob.</TableHead>
                <TableHead className="w-20 text-right">Ret. Esperado</TableHead>
                <TableHead className="w-20 text-right">Risco</TableHead>
                <TableHead className="w-24 text-center">Status</TableHead>
                <TableHead className="w-16 text-center">Horizonte</TableHead>
                <TableHead className="w-20">Estratégia</TableHead>
                <TableHead className="w-12">Ação</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtradas.length === 0 ? (
                <TableRow>
                  <td colSpan={11} className="text-center text-muted-foreground py-8">
                    Nenhuma oportunidade encontrada
</td>
                </TableRow>
              ) : (
                filtradas.map((opp) => (
                  <TableRow key={opp.ticker}>
                    <TableCell className="font-medium">{opp.ticker}</TableCell>
                    <TableCell className="text-right text-sm text-muted-foreground">{opp.nome}</TableCell>
                    <TableCell className="w-32 text-right text-sm text-muted-foreground">{opp.setor || '—'}</TableCell>
                    <TableCell className="w-16 text-center">
                      <div className="w-full bg-secondary/50 rounded-full h-3">
                        <div className="bg-primary h-3 rounded-full" style={{ width: `${opp.score}%` }} />
                      </div>
                    </TableCell>
                    <TableCell className="w-20 text-center">{opp.probabilidade}%</TableCell>
                    <TableCell className="w-20 text-right">{opp.retorno_esperado}%</TableCell>
                    <TableCell className="w-20 text-right">{opp.risco}%</TableCell>
                    <TableCell className="w-24 text-center">
                      <Badge variant="default" className="text-xs capitalize">
                        {statusLabel[opp.status] || opp.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="w-16 text-center">{opp.horizonte}</TableCell>
                    <TableCell className="w-20 text-sm text-muted-foreground">{opp.estrategia}</TableCell>
                    <TableCell className="w-12">
                      <button
                        className="text-muted-foreground hover:text-primary transition-colors"
                        title="Ver análise"
                      >
                        <ChevronRight size={16} />
                      </button>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
        {filtradas.length === 0 && (
          <div className="p-4 text-center text-sm text-muted-foreground">
            Não há oportunidades com estratégias promovidas no Knowledge Engine.
          </div>
        )}
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Critérios de Ranking</h2>
        <ul className="space-y-2 text-sm text-muted-foreground">
          <li>• Score: derivado do Sharpe da versão promovida (máx. 100)</li>
          <li>• Probabilidade: calibrada a partir do Sharpe (50% base + 10% × Sharpe)</li>
          <li>• Retorno esperado: retorno da versão promovida (out-of-sample)</li>
          <li>• Risco: inverso do score (100 − score)</li>
          <li>• Fonte: Knowledge Engine (point-in-time, sem look-ahead)</li>
        </ul>
      </div>
    </div>
  )
}
