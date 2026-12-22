// Análise de Ação (P17) — consome API real: /api/stocks/{ticker}.

import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { getStockAnalysis, StockAnalysisDetail } from '@/services/api'
import { Link } from 'react-router-dom'

export default function StockAnalysis() {
  const { ticker } = useParams<{ ticker: string }>()
  const [detail, setDetail] = useState<StockAnalysisDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!ticker) return
    const tickerAtual = ticker
    let cancelled = false
    async function carregar() {
      try {
        setLoading(true)
        const data = await getStockAnalysis(tickerAtual)
        if (!cancelled) {
          setDetail(data)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Erro ao carregar análise')
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    carregar()
    return () => {
      cancelled = true
    }
  }, [ticker])

  if (loading) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold">Análise: {ticker ?? '—'}</h1>
        <p className="text-muted-foreground">Carregando…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao carregar a análise</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
        <p className="text-sm mt-2">
          Registre estratégias para este ticker no Knowledge Engine para visualizar a análise.
        </p>
      </div>
    )
  }

  if (!detail || !ticker) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold">Análise: {ticker ?? '—'}</h1>
        <p className="text-muted-foreground">Nenhum dado disponível.</p>
      </div>
    )
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Análise: {detail.ticker}</h1>
          <p className="text-muted-foreground">
            Estratégias registradas e versão recomendada no Knowledge Engine
          </p>
        </div>
        <div className="flex gap-2">
          <Badge variant="default">Ativo: {detail.ticker}</Badge>
          <Link to="/" className="px-3 py-1 rounded-md text-sm border border-border bg-secondary text-secondary-foreground hover:bg-accent transition-colors">
            Voltar
          </Link>
        </div>
      </div>

      {detail.estrategias.length === 0 ? (
        <div className="rounded-xl border border-border bg-card p-6 text-center">
          <p className="text-sm text-muted-foreground">
            Nenhuma estratégia registrada para {detail.ticker}.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="lg:col-span-1 rounded-xl border border-border bg-card p-6">
            <h2 className="text-sm font-semibold mb-4">Estratégias</h2>
            <div className="space-y-3">
              {detail.estrategias.map((e, i) => (
                <div key={i} className="p-3 rounded border border-border/50">
                  <div className="flex justify-between items-start mb-1">
                    <span className="font-medium text-sm">{e.nome}</span>
                    <Badge variant="outline" className="text-xs">
                      {e.estado_homologacao}
                    </Badge>
                  </div>
                  <div className="text-xs text-muted-foreground mb-1">
                    Tipo: {e.tipo} · v{e.versao_atual} · {e.ativa ? 'Ativa' : 'Inativa'}
                  </div>
                  {e.ultima_versao && (
                    <div className="mt-2 p-2 rounded bg-secondary/50 text-xs text-muted-foreground">
                      <div className="flex justify-between mb-1">
                        <span>Última versão:</span>
                        <span className="font-medium">v{e.ultima_versao.versao}</span>
                      </div>
                      <div className="flex justify-between mb-1">
                        <span>Origem:</span>
                        <span>{e.ultima_versao.origem}</span>
                      </div>
                      <div className="flex justify-between">
                        <span>Data:</span>
                        <span>{e.ultima_versao.data_criacao}</span>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="lg:col-span-1 rounded-xl border border-border bg-card p-6">
            <h2 className="text-sm font-semibold mb-4">Métricas da Versão Recomendada</h2>
            <div className="space-y-3">
              {detail.estrategias
                .filter((e) => e.ultima_versao)
                .flatMap((e) =>
                  Object.entries(e.ultima_versao!.metricas).map(([nome, valor]) => ({
                    nome,
                    valor,
                    estrategia: e.nome,
                  }))
                )
                .slice(0, 8)
                .map((m) => (
                  <div key={`${m.estrategia}-${m.nome}`} className="flex justify-between items-center p-2 rounded border border-border/50">
                    <span className="text-sm text-muted-foreground">{m.nome}</span>
                    <span className="text-sm font-medium">{m.valor.toFixed(3)}</span>
                  </div>
                ))}
              {detail.estrategias.filter((e) => !e.ultima_versao).length > 0 && (
                <div className="p-2 rounded border border-border/50 text-xs text-muted-foreground">
                  Algumas estratégias não possuem versão promovida com métricas.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Sobre os Dados</h2>
        <p className="text-sm text-muted-foreground">
          Todos os dados exibidos são provenientes do Knowledge Engine (P9) e respeitam o
          princípio point-in-time. Não há dados fictícios nem look-ahead bias. Preços,
          indicadores técnicos e sinais históricos são preenchidos apenas quando há
          versões registradas com métricas de validação.
        </p>
      </div>
    </div>
  )
}
