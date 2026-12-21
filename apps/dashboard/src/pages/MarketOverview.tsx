import { useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { useMarketData } from '@/contexts/MarketDataContext'

export default function MarketOverview() {
  const { connected } = useMarketData()
  const [filter, setFilter] = useState('all')

  const sectors = [
    { name: 'Bancos', count: 8, change: '+1.2%', up: true },
    { name: 'Varejo', count: 6, change: '-0.5%', up: false },
    { name: 'Mineração', count: 4, change: '+2.1%', up: true },
    { name: 'Energia Elétrica', count: 5, change: '+0.8%', up: true },
    { name: 'Bebidas', count: 2, change: '-1.2%', up: false },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Visão Geral do Mercado — B3</h1>
        <div className="flex gap-2">
          {['all', 'banks', 'retail', 'mining', 'energy'].map((f) => (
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

      <div className="rounded-xl border border-border bg-card p-6">
        <div className="flex justify-between items-end mb-6">
          <div>
            <h2 className="text-sm font-semibold">Desempenho por Setor</h2>
            <p className="text-sm text-muted-foreground">Última atualização: {connected ? 'em tempo real' : 'dados não disponíveis'}</p>
          </div>
        </div>

        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Setor</TableHead>
              <TableHead className="text-right">Ativos</TableHead>
              <TableHead className="text-right">Variação</TableHead>
              <TableHead className="text-right">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sectors.map((sector) => (
              <TableRow key={sector.name}>
                <TableCell className="font-medium">{sector.name}</TableCell>
                <TableCell className="text-right">{sector.count}</TableCell>
                <TableCell className="text-right">
                  {sector.change}
                </TableCell>
                <TableCell className="text-right">
                  <Badge variant={sector.up ? 'default' : 'destructive'}>
                    {sector.up ? 'Alta' : 'Baixa'}
                  </Badge>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}
