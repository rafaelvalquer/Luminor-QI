// Explorador de Estratégias (P17) — consome API real: /api/strategies, /api/strategies/available.

import { useEffect, useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { listStrategies, listAvailableStrategies, StrategySummary } from '@/services/api'

export default function StrategyExplorer() {
  const [strategies, setStrategies] = useState<StrategySummary[]>([])
  const [available, setAvailable] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const [strats, avail] = await Promise.all([listStrategies(), listAvailableStrategies()])
        if (!cancelled) {
          setStrategies(strats)
          setAvailable(avail)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar estratégias')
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
        <h1 className="text-2xl font-bold">Explorador de Estratégias</h1>
        <p className="text-muted-foreground">Carregando…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar estratégias</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  const estrategiasRegistradas = strategies.filter((s) => s.nome && s.nome.length > 0)
  const tipos = Array.from(new Set(strategies.map((s) => s.tipo)))

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Explorador de Estratégias</h1>
          <p className="text-muted-foreground">
            Estratégias registradas e disponíveis no Knowledge Engine
          </p>
        </div>
        <div className="flex gap-2">
          {tipos.map((tipo) => (
            <button
              key={tipo}
              className="px-3 py-1 rounded-md text-sm border transition-colors bg-secondary text-secondary-foreground border-border hover:bg-accent"
            >
              {tipo}
            </button>
          ))}
          <button className="px-3 py-1 rounded-md text-sm border transition-colors bg-secondary text-secondary-foreground border-border hover:bg-accent">
            Todas
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <div className="flex justify-between items-end mb-4">
          <div>
            <h2 className="text-sm font-semibold">Estratégias Registradas</h2>
            <p className="text-sm text-muted-foreground">{estrategiasRegistradas.length} estratégias</p>
          </div>
          <Badge variant="default" className="text-xs">
            {available.length} tipos disponíveis
          </Badge>
        </div>
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Nome</TableHead>
                <TableHead className="w-32 text-right">Tipo</TableHead>
                <TableHead className="w-16 text-center">Ativa</TableHead>
                <TableHead className="w-24 text-left">Homologação</TableHead>
                <TableHead className="w-16 text-center">Versão</TableHead>
                <TableHead className="w-24">Ativo</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {estrategiasRegistradas.length === 0 ? (
                <TableRow>
                  <td colSpan={7} className="text-center text-muted-foreground py-8">
                    Nenhuma estratégia registrada
</td>
                </TableRow>
              ) : (
                estrategiasRegistradas.map((s) => (
                  <TableRow key={s.strategy_id}>
                    <TableCell className="text-xs font-mono text-muted-foreground">{s.strategy_id}</TableCell>
                    <TableCell className="font-medium">{s.nome}</TableCell>
                    <TableCell className="w-32 text-right text-sm text-muted-foreground">{s.tipo}</TableCell>
                    <TableCell className="w-16 text-center">
                      <Badge variant={s.ativa ? 'default' : 'secondary'}>{s.ativa ? 'Sim' : 'Não'}</Badge>
                    </TableCell>
                    <TableCell className="w-24 text-left">
                      <Badge variant="outline" className="text-xs capitalize">
                        {s.estado_homologacao}
                      </Badge>
                    </TableCell>
                    <TableCell className="w-16 text-center">{s.versao_atual}</TableCell>
                    <TableCell className="w-24">{s.ativo || '—'}</TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </div>

      {available.length > 0 && (
        <div className="rounded-xl border border-border bg-card p-6">
          <h2 className="text-sm font-semibold mb-4">Tipos de Estratégia Disponíveis</h2>
          <div className="flex flex-wrap gap-2">
            {available.map((tipo) => (
              <Badge key={tipo} variant="outline" className="text-sm cursor-pointer hover:bg-secondary hover:text-secondary-foreground transition-colors">
                {tipo}
              </Badge>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Sobre o Explorador</h2>
        <p className="text-sm text-muted-foreground">
          As estratégias listadas são aquelas registradas no Knowledge Engine (P9) com
          histórico de versões e estado de homologação. Cada versão armazena métricas
          de validação fora da amostra. Não são usadas estratégias pré-codificadas nem
          dados fictícios.
        </p>
      </div>
    </div>
  )
}
