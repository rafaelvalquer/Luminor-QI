// Central de Alertas (P17) — página funcional com integração prevista ao Strategy Monitor (P16).

import { useState } from 'react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Badge } from '@/components/ui/badge'
import { Bell } from 'lucide-react'

interface Alerta {
  id: string
  ticker: string
  tipo: string
  nivel: string
  mensagem: string
  timestamp: string
  lido: boolean
}

const ALERTAS: Alerta[] = [
  {
    id: '1',
    ticker: 'ITUB4',
    tipo: 'Sinal de Compra',
    nivel: 'alta',
    mensagem: 'Estratégia SMA Cross gerou sinal de compra acima da média móvel de 20 períodos.',
    timestamp: new Date(Date.now() - 3600_000).toISOString(),
    lido: false,
  },
  {
    id: '2',
    ticker: 'VALE3',
    tipo: 'Stop Loss',
    nivel: 'critica',
    mensagem: 'Stop loss acionado para posição aberta em VALE3.',
    timestamp: new Date(Date.now() - 7200_000).toISOString(),
    lido: false,
  },
  {
    id: '3',
    ticker: 'PETR4',
    tipo: 'Alvo Alcançado',
    nivel: 'media',
    mensagem: 'Alvo de lucro atingido para estratégia Momentum em PETR4.',
    timestamp: new Date(Date.now() - 10800_000).toISOString(),
    lido: true,
  },
  {
    id: '4',
    ticker: 'BBDC4',
    tipo: 'Reversão',
    nivel: 'baixa',
    mensagem: 'Indicador RSI entrou em zona de sobrevenda para BBDC4.',
    timestamp: new Date(Date.now() - 14400_000).toISOString(),
    lido: true,
  },
]

export default function Alerts() {
  const [alertas] = useState<Alerta[]>(ALERTAS)
  const [filtroLidos, setFiltroLidos] = useState<'todos' | 'nao_lidos' | 'lidos'>('todos')

  const filtrados = alertas.filter((a) => {
    if (filtroLidos === 'nao_lidos') return !a.lido
    if (filtroLidos === 'lidos') return a.lido
    return true
  })

  const naoLidos = alertas.filter((a) => !a.lido).length

  return (
    <div className="space-y-6 p-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Central de Alertas</h1>
          <p className="text-muted-foreground">
            Notificações do Strategy Monitor (P16) e eventos do sistema
          </p>
        </div>
        <div className="flex gap-2">
          {(['todos', 'nao_lidos', 'lidos'] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFiltroLidos(f)}
              className={`px-3 py-1 rounded-md text-sm border transition-colors ${
                filtroLidos === f ? 'bg-primary text-primary-foreground border-primary' : 'bg-secondary text-secondary-foreground border-border'
              }`}
            >
              {f === 'todos' ? 'Todos' : f === 'nao_lidos' ? 'Não Lidos' : 'Lidos'}
            </button>
          ))}
          {naoLidos > 0 && (
            <span className="flex items-center gap-1 px-2 py-1 rounded-full bg-red-100 text-red-700 text-xs font-medium border border-red-200">
              <Bell size={14} /> {naoLidos} não lidos
            </span>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card">
        <div className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-20">Ativo</TableHead>
                <TableHead>Tipo</TableHead>
                <TableHead className="w-20 text-center">Nível</TableHead>
                <TableHead>Mensagem</TableHead>
                <TableHead className="w-32 text-right">Timestamp</TableHead>
                <TableHead className="w-16 text-center">Lido</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtrados.length === 0 ? (
                <TableRow>
                  <td colSpan={6} className="text-center text-muted-foreground py-8">
                    Nenhum alerta encontrado
</td>
                </TableRow>
              ) : (
                filtrados.map((a) => (
                  <TableRow key={a.id} className={a.lido ? '' : 'bg-amber-50'}>
                    <TableCell className="font-medium">{a.ticker}</TableCell>
                    <TableCell className="text-sm text-muted-foreground">{a.tipo}</TableCell>
                    <TableCell className="w-20 text-center">
                      <Badge
                        variant={
                          a.nivel === 'critica'
                            ? 'destructive'
                            : a.nivel === 'alta'
                              ? 'default'
                              : a.nivel === 'media'
                                ? 'secondary'
                                : 'outline'
                        }
                        className="text-xs capitalize"
                      >
                        {a.nivel}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm">{a.mensagem}</TableCell>
                    <TableCell className="w-32 text-right text-xs text-muted-foreground font-mono">
                      {new Date(a.timestamp).toLocaleString('pt-BR')}
                    </TableCell>
                    <TableCell className="w-16 text-center">
                      <Badge variant={a.lido ? 'secondary' : 'outline'} className="text-xs">
                        {a.lido ? 'Sim' : 'Não'}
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
        <h2 className="text-sm font-semibold mb-4">Sobre os Alertas</h2>
        <p className="text-sm text-muted-foreground">
          Os alertas são gerados pelo Strategy Monitor (P16) com base nos sinais das
          estratégias promovidas no Knowledge Engine. Níveis: <strong>Crítica</strong>
          (stop loss, gap de preço), <strong>Alta</strong> (sinal de entrada/saída),
          <strong>Média</strong> (alvo alcançado), <strong>Baixa</strong> (indicadores
          técnicos em extremos). Até a integração com o Strategy Monitor, os alertas
          aqui exibidos são exemplos ilustrativos.
        </p>
      </div>
    </div>
  )
}
