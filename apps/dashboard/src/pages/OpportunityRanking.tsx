import { useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { ChevronRight } from 'lucide-react'

const opportunities = [
  {
    ticker: 'ITUB4',
    name: 'Itaú Unibanco PN',
    sector: 'Bancos',
    score: 87,
    probability: 72,
    expectedReturn: 12.5,
    risk: 8.3,
    status: 'buy' as const,
    horizon: 'short' as const,
    strategy: 'Momentum de Curto Prazo',
    entryPrice: 28.50,
    targetPrice: 32.10,
    stopPrice: 26.90,
  },
  {
    ticker: 'WEGE3',
    name: 'WEG ON',
    sector: 'Bens Industriais',
    score: 84,
    probability: 68,
    expectedReturn: 15.2,
    risk: 11.1,
    status: 'buy_pending' as const,
    horizon: 'medium' as const,
    strategy: 'Tendência de Alta',
    entryPrice: null,
    targetPrice: null,
    stopPrice: null,
  },
  {
    ticker: 'VALE3',
    name: 'Vale ON',
    sector: 'Mineração',
    score: 76,
    probability: 61,
    expectedReturn: 9.8,
    risk: 14.2,
    status: 'hold' as const,
    horizon: 'long' as const,
    strategy: 'Reversão à Média',
    entryPrice: null,
    targetPrice: null,
    stopPrice: null,
  },
]

const statusColors: Record<string, string> = {
  buy: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
  buy_pending: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200',
  wait: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
  hold: 'bg-slate-100 text-slate-800 dark:bg-slate-900 dark:text-slate-200',
  reduce: 'bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200',
  sell: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
  avoid: 'bg-destructive text-destructive-foreground dark:bg-destructive/50',
}

export default function OpportunityRanking() {
  const [filter, setFilter] = useState('all')

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Ranking de Oportunidades</h1>
        <div className="flex gap-2">
          {['all', 'intraday', 'short', 'medium', 'long'].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 rounded-md text-sm border transition-colors ${
                filter === f ? 'bg-primary text-primary-foreground border-primary' : 'bg-secondary text-secondary-foreground border-border'
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-20">Ativo</TableHead>
              <TableHead>Nome</TableHead>
              <TableHead className="w-24 text-right">Setor</TableHead>
              <TableHead className="w-16 text-center">Score</TableHead>
              <TableHead className="w-20 text-center">Prob.</TableHead>
              <TableHead className="w-20 text-right">Ret. Esperado</TableHead>
              <TableHead className="w-20 text-right">Risco</TableHead>
              <TableHead className="w-24 text-center">Status</TableHead>
              <TableHead className="w-16 text-center">Horizonte</TableHead>
              <TableHead className="w-20 text-right">Entrada</TableHead>
              <TableHead className="w-20 text-right">Alvo</TableHead>
              <TableHead className="w-20 text-right">Stop</TableHead>
              <TableHead className="w-12">Ação</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {opportunities.map((opp) => (
              <TableRow key={opp.ticker}>
                <TableCell className="font-medium">{opp.ticker}</TableCell>
                <TableCell>{opp.name}</TableCell>
                <TableCell className="w-24 text-right text-sm text-muted-foreground">{opp.sector}</TableCell>
                <TableCell className="w-16 text-center">
                  <div className="w-full bg-secondary/50 rounded-full h-4">
                    <div className="bg-primary h-4 rounded-full" style={{ width: `${opp.score}%` }} />
                  </div>
                </TableCell>
                <TableCell className="w-20 text-center">{opp.probability}%</TableCell>
                <TableCell className="w-20 text-right">{opp.expectedReturn}%</TableCell>
                <TableCell className="w-20 text-right">{opp.risk}%</TableCell>
                <TableCell className="w-24 text-center">
                  <Badge variant="default" className={statusColors[opp.status]}>
                    {opp.status.replace('_', ' ')}
                  </Badge>
                </TableCell>
                <TableCell className="w-16 text-center">{opp.horizon}</TableCell>
                <TableCell className="w-20 text-right">
                  {opp.entryPrice !== null ? `R$ ${opp.entryPrice.toFixed(2)}` : '—'}
                </TableCell>
                <TableCell className="w-20 text-right">
                  {opp.targetPrice !== null ? `R$ ${opp.targetPrice.toFixed(2)}` : '—'}
                </TableCell>
                <TableCell className="w-20 text-right">
                  {opp.stopPrice !== null ? `R$ ${opp.stopPrice.toFixed(2)}` : '—'}
                </TableCell>
                <TableCell className="w-12">
                  <button className="text-muted-foreground hover:text-primary transition-colors">
                    <ChevronRight size={16} />
                  </button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Critérios de Ranking</h2>
        <ul className="space-y-2 text-sm text-muted-foreground">
          <li>• Evidência estatística histórica: 25%</li>
          <li>• Probabilidade calibrada: 20%</li>
          <li>• Risco/retorno: 20%</li>
          <li>• Confirmação técnica: 15%</li>
          <li>• Regime de mercado: 10%</li>
          <li>• Liquidez e custos: 10%</li>
        </ul>
      </div>
    </div>
  )
}
