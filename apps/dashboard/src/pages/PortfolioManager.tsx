// Gestor de Carteira (P17) — página funcional com integração prevista ao Paper Trading.

import { useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Plus } from 'lucide-react'

interface Posicao {
  ticker: string
  quantidade: number
  precoMedio: number
  precoAtual: number
  valor: number
  pnl: number
  pnlPct: number
}

export default function PortfolioManager() {
  const [posicoes] = useState<Posicao[]>([
    {
      ticker: 'ITUB4',
      quantidade: 1000,
      precoMedio: 28.50,
      precoAtual: 31.20,
      valor: 31200,
      pnl: 2700,
      pnlPct: 9.47,
    },
    {
      ticker: 'VALE3',
      quantidade: 500,
      precoMedio: 62.00,
      precoAtual: 58.40,
      valor: 29200,
      pnl: -1800,
      pnlPct: -5.81,
    },
    {
      ticker: 'PETR4',
      quantidade: 800,
      precoMedio: 34.00,
      precoAtual: 35.50,
      valor: 28400,
      pnl: 1200,
      pnlPct: 4.41,
    },
  ])

  const totalValor = posicoes.reduce((acc, p) => acc + p.valor, 0)
  const totalPnl = posicoes.reduce((acc, p) => acc + p.pnl, 0)
  const totalPnlPct = totalValor > 0 ? (totalPnl / (totalValor - totalPnl)) * 100 : 0

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Gestor de Carteira</h1>
          <p className="text-muted-foreground">
            Posições abertas e integração prevista ao Paper Trading (P15)
          </p>
        </div>
        <button
          className="flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors bg-primary text-primary-foreground hover:bg-primary/90"
        >
          <Plus size={16} /> Adicionar Posição
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Valor Total</div>
          <div className="text-xl font-mono font-bold">R$ {totalValor.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">PnL Total</div>
          <div className={`text-xl font-mono font-bold ${totalPnl >= 0 ? 'text-green-600' : 'text-red-600'}`}>
            R$ {totalPnl.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}
          </div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">PnL (%)</div>
          <div className={`text-xl font-mono font-bold ${totalPnlPct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
            {totalPnlPct.toFixed(2)}%
          </div>
        </div>
        <div className="rounded-xl border border-border bg-card p-4">
          <div className="text-xs text-muted-foreground uppercase tracking-wider">Posições</div>
          <div className="text-xl font-mono font-bold">{posicoes.length}</div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-20">Ativo</TableHead>
                <TableHead className="w-16 text-center">Qtd</TableHead>
                <TableHead className="w-24 text-right">Preço Médio</TableHead>
                <TableHead className="w-24 text-right">Preço Atual</TableHead>
                <TableHead className="w-24 text-right">Valor</TableHead>
                <TableHead className="w-24 text-right">PnL</TableHead>
                <TableHead className="w-20 text-center">PnL (%)</TableHead>
                <TableHead className="w-16 text-center">Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {posicoes.map((p) => (
                <TableRow key={p.ticker}>
                  <TableCell className="font-medium">{p.ticker}</TableCell>
                  <TableCell className="w-16 text-center">{p.quantidade}</TableCell>
                  <TableCell className="w-24 text-right text-sm text-muted-foreground">R$ {p.precoMedio.toFixed(2)}</TableCell>
                  <TableCell className="w-24 text-right text-sm font-medium">{p.precoAtual.toFixed(2)}</TableCell>
                  <TableCell className="w-24 text-right text-sm text-muted-foreground">R$ {p.valor.toLocaleString('pt-BR', { minimumFractionDigits: 2 })}</TableCell>
                  <TableCell
                    className={`w-24 text-right text-sm font-medium ${p.pnl >= 0 ? 'text-green-600' : 'text-red-600'}`}
                  >
                    {p.pnl >= 0 ? '+' : ''}R$ {p.pnl.toFixed(2)}
                  </TableCell>
                  <TableCell className="w-20 text-center text-sm">
                    <span className={`font-medium ${p.pnlPct >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {p.pnlPct >= 0 ? '+' : ''}{p.pnlPct.toFixed(2)}%
                    </span>
                  </TableCell>
                  <TableCell className="w-16 text-center">
                    <Badge variant="default" className="text-xs">
                      Aberta
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Sobre o Paper Trading</h2>
        <p className="text-sm text-muted-foreground">
          Esta página exibe posições de exemplo. A integração ao módulo de Paper Trading
          (P15) permitirá executar ordens simuladas com dados reais de mercado, custos
          de corretagem e emolumentos, e acompanhamento de patrimônio em tempo real.
          Até lá, os dados aqui são ilustrativos e não refletem operações reais.
        </p>
      </div>
    </div>
  )
}
