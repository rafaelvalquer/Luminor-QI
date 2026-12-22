// Simulador de Investimentos (P17) — consome API real: /api/backtest.

import { useEffect, useState, useCallback } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Play, RefreshCw, Timer, TrendingUp } from 'lucide-react'
import { runBacktest, BacktestRequest, CandleIn, BacktestResponse } from '@/services/api'

const MESES_PADRAO = 12
const DIAS_POR_MES = 21

function gerarCandlesSimulados(meses: number, precoInicial: number): CandleIn[] {
  const candles: CandleIn[] = []
  let preco = precoInicial
  const hoje = new Date()
  hoje.setHours(0, 0, 0, 0)
  hoje.setDate(hoje.getDate() - meses * DIAS_POR_MES)

  for (let d = 0; d < meses * DIAS_POR_MES; d++) {
    const ts = new Date(hoje)
    ts.setDate(hoje.getDate() + d)
    const variacao = (Math.random() - 0.5) * 0.04
    const open = preco
    const close = preco * (1 + variacao)
    const high = Math.max(open, close) * (1 + Math.random() * 0.02)
    const low = Math.min(open, close) * (1 - Math.random() * 0.02)
    const volume = Math.floor(1_000_000 + Math.random() * 5_000_000)

    candles.push({
      ts: ts.toISOString(),
      open: Number(open.toFixed(2)),
      high: Number(high.toFixed(2)),
      low: Number(low.toFixed(2)),
      close: Number(close.toFixed(2)),
      volume,
    })
    preco = close
  }
  return candles
}

export default function InvestmentSimulator() {
  const [capitalInicial, setCapitalInicial] = useState(100000)
  const [taxaCorretagem, setTaxaCorretagem] = useState(0.001)
  const [taxaEmolumentos, setTaxaEmolumentos] = useState(0.0002)
  const [slippage, setSlippage] = useState(0.0005)
  const [desfase, setDesfase] = useState(1)
  const [stopPct, setStopPct] = useState(0.05)
  const [alvoPct, setAlvoPct] = useState(0.10)
  const [fatorAlocacao, setFatorAlocacao] = useState(0.10)
  const [meses, setMeses] = useState(MESES_PADRAO)
  const [precoInicial, setPrecoInicial] = useState(30.00)
  const [strategy, setStrategy] = useState('sma_cross')

  const [resultado, setResultado] = useState<BacktestResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const executar = useCallback(async () => {
    const candles = gerarCandlesSimulados(meses, precoInicial)
    const req: BacktestRequest = {
      candles,
      strategy,
      capital_inicial: capitalInicial,
      taxa_corretagem: taxaCorretagem,
      taxa_emolumentos: taxaEmolumentos,
      slippage,
      desfase_execucao: desfase,
      stop_pct: stopPct,
      alvo_pct: alvoPct,
      fator_alocacao: fatorAlocacao,
    }
    setLoading(true)
    setError(null)
    setResultado(null)
    try {
      const res = await runBacktest(req)
      setResultado(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Erro ao executar backtest')
    } finally {
      setLoading(false)
    }
    },
    [
      strategy,
      capitalInicial,
      taxaCorretagem,
      taxaEmolumentos,
      slippage,
      desfase,
      stopPct,
      alvoPct,
      fatorAlocacao,
      meses,
      precoInicial,
    ],
  )

  useEffect(() => {
    executar()
  }, [executar])

  if (loading && !resultado) {
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold">Simulador de Investimentos</h1>
        <p className="text-muted-foreground">Executando backtest…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 rounded-xl border border-destructive/50 bg-destructive/10 text-destructive">
        <h2 className="text-sm font-semibold">Erro ao executar simulação</h2>
        <p className="text-sm text-muted-foreground">{error}</p>
      </div>
    )
  }

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Simulador de Investimentos</h1>
          <p className="text-muted-foreground">
            Teste de estratégias com parâmetros ajustáveis
          </p>
        </div>
        <button
          onClick={executar}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <RefreshCw size={16} /> {loading ? 'Executando…' : 'Reexecutar'}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="rounded-xl border border-border bg-card p-3">
          <div className="flex items-center gap-2 mb-2">
            <Play className="w-4 h-4 text-muted-foreground" />
            <label className="text-xs font-medium text-muted-foreground">Estratégia</label>
          </div>
          <select
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
            className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm text-foreground focus:ring-1 focus:ring-ring"
          >
            <option value="sma_cross">SMA Cross</option>
            <option value="ema_cross">EMA Cross</option>
            <option value="rsi">RSI</option>
            <option value="momentum">Momentum</option>
            <option value="reversao_media">Reversão à Média</option>
            <option value="rompimento">Rompimento</option>
            <option value="bollinger">Bollinger</option>
            <option value="adx">ADX</option>
            <option value="macd">MACD</option>
          </select>
        </div>

        <div className="rounded-xl border border-border bg-card p-3">
          <div className="flex items-center gap-2 mb-2">
            <Timer className="w-4 h-4 text-muted-foreground" />
            <label className="text-xs font-medium text-muted-foreground">Período (meses)</label>
          </div>
          <input
            type="number"
            value={meses}
            onChange={(e) => setMeses(parseInt(e.target.value) || 1)}
            min="1"
            max="60"
            className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm text-foreground focus:ring-1 focus:ring-ring"
          />
        </div>

        <div className="rounded-xl border border-border bg-card p-3">
          <div className="flex items-center gap-2 mb-2">
            <TrendingUp className="w-4 h-4 text-muted-foreground" />
            <label className="text-xs font-medium text-muted-foreground">Preço Inicial (R$)</label>
          </div>
          <input
            type="number"
            value={precoInicial}
            onChange={(e) => setPrecoInicial(parseFloat(e.target.value) || 1)}
            step="0.01"
            min="0.01"
            className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm text-foreground focus:ring-1 focus:ring-ring"
          />
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Parâmetros de Execução</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Capital Inicial (R$)</label>
            <input
              type="number"
              value={capitalInicial}
              onChange={(e) => setCapitalInicial(parseInt(e.target.value) || 0)}
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Taxa Corretagem</label>
            <input
              type="number"
              value={taxaCorretagem}
              onChange={(e) => setTaxaCorretagem(parseFloat(e.target.value) || 0)}
              step="0.0001"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Taxa Emolumentos</label>
            <input
              type="number"
              value={taxaEmolumentos}
              onChange={(e) => setTaxaEmolumentos(parseFloat(e.target.value) || 0)}
              step="0.0001"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Slippage</label>
            <input
              type="number"
              value={slippage}
              onChange={(e) => setSlippage(parseFloat(e.target.value) || 0)}
              step="0.0001"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Desfase (candles)</label>
            <input
              type="number"
              value={desfase}
              onChange={(e) => setDesfase(parseInt(e.target.value) || 0)}
              min="0"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Stop (%)</label>
            <input
              type="number"
              value={stopPct}
              onChange={(e) => setStopPct(parseFloat(e.target.value) || 0)}
              step="0.01"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Alvo (%)</label>
            <input
              type="number"
              value={alvoPct}
              onChange={(e) => setAlvoPct(parseFloat(e.target.value) || 0)}
              step="0.01"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-muted-foreground">Fator Alocação</label>
            <input
              type="number"
              value={fatorAlocacao}
              onChange={(e) => setFatorAlocacao(parseFloat(e.target.value) || 0)}
              step="0.01"
              min="0"
              max="1"
              className="w-full bg-background border border-input rounded-md px-2 py-1.5 text-sm focus:ring-1 focus:ring-ring"
            />
          </div>
        </div>
      </div>

      {resultado && (
        <div className="rounded-xl border border-border bg-card p-6">
          <h2 className="text-sm font-semibold mb-4">Resultado da Simulação</h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Capital Inicial</div>
              <div className="text-lg font-mono font-bold">R$ {resultado.capital_inicial.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Patrimônio Final</div>
              <div className={`text-lg font-mono font-bold ${resultado.lucro_pct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                R$ {resultado.patrimonio_final.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}
              </div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Lucro (%)</div>
              <div className={`text-lg font-mono font-bold ${resultado.lucro_pct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                {resultado.lucro_pct.toFixed(2)}%
              </div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Max Drawdown</div>
              <div className="text-lg font-mono font-bold text-red-600">{resultado.max_drawdown.toFixed(2)}%</div>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Operações</div>
              <div className="text-lg font-mono font-bold">{resultado.num_operacoes}</div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Win Rate</div>
              <div className="text-lg font-mono font-bold">{resultado.win_rate.toFixed(1)}%</div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Sharpe</div>
              <div className="text-lg font-mono font-bold">{resultado.sharpe?.toFixed(2) ?? '—'}</div>
            </div>
            <div className="p-3 rounded border border-border/50">
              <div className="text-xs text-muted-foreground uppercase tracking-wider">Profit Factor</div>
              <div className="text-lg font-mono font-bold">{resultado.profit_factor.toFixed(2)}</div>
            </div>
          </div>
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>#</TableHead>
                  <TableHead className="text-right">Entrada</TableHead>
                  <TableHead className="text-right">Saída</TableHead>
                  <TableHead className="text-right">Qtd</TableHead>
                  <TableHead className="text-right">Custo Entrada</TableHead>
                  <TableHead className="text-right">Custo Saída</TableHead>
                  <TableHead className="text-right">PnL</TableHead>
                  <TableHead>Motivo Saída</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {resultado.trades.length === 0 ? (
                  <TableRow>
                    <td colSpan={8} className="text-center text-muted-foreground py-4">
                      Nenhuma operação executada
</td>
                  </TableRow>
                ) : (
                  resultado.trades.map((t, i) => (
                    <TableRow key={t.trade_id}>
                      <TableCell className="text-xs text-muted-foreground">{i + 1}</TableCell>
                      <TableCell className="text-right text-xs font-mono text-muted-foreground">{String(t.timestamp_entrada)}</TableCell>
                      <TableCell className="text-right text-xs font-mono text-muted-foreground">{t.timestamp_saida ? String(t.timestamp_saida) : '—'}</TableCell>
                      <TableCell className="text-right text-xs">{t.quantidade}</TableCell>
                      <TableCell className="text-right text-xs">R$ {t.custo_entrada.toFixed(2)}</TableCell>
                      <TableCell className="text-right text-xs">R$ {t.custo_saida.toFixed(2)}</TableCell>
                      <TableCell
                        className={`text-right text-xs font-mono ${(t.pnl_realizado ?? 0) >= 0 ? 'text-green-600' : 'text-red-600'}`}
                      >
                        {t.pnl_realizado ? `R$ ${t.pnl_realizado.toFixed(2)}` : '—'}
                      </TableCell>
                      <TableCell className="text-xs text-muted-foreground">{t.motivo_saida}</TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </div>
          <p className="text-xs text-muted-foreground mt-3">
            Reconciliado: {resultado.reconciliado ? 'Sim' : 'Não'} · Custos totais: R$ {resultado.total_custos.toFixed(2)}
          </p>
        </div>
      )}
    </div>
  )
}
