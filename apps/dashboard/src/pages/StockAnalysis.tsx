import { useParams } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'

export default function StockAnalysis() {
  const { ticker } = useParams<{ ticker: string }>()

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Análise: {ticker}</h1>
          <p className="text-muted-foreground">Análise quantitativa individual</p>
        </div>
        <div className="flex gap-2">
          <Badge variant="default">Ativo: {ticker}</Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="col-span-1 lg:col-span-2">
          <div className="rounded-xl border border-border bg-card p-6 h-96">
            <h2 className="text-sm font-semibold mb-4">Gráfico de Candles</h2>
            <div className="h-full flex items-center justify-center text-muted-foreground">
              Gráfico de candles — {ticker} (dados da engine)
            </div>
          </div>
        </div>
        <div className="col-span-1 lg:col-span-2">
          <div className="rounded-xl border border-border bg-card p-6">
            <h2 className="text-sm font-semibold mb-4">Indicadores</h2>
            <div className="space-y-3">
              <div className="flex justify-between text-sm">
                <span>RSI (14)</span>
                <span className="font-medium">62.4</span>
              </div>
              <div className="flex justify-between text-sm">
                <span>MACD</span>
                <span className="font-medium">0.15</span>
              </div>
              <div className="flex justify-between text-sm">
                <span>BB Superior</span>
                <span className="font-medium">—</span>
              </div>
              <div className="flex justify-between text-sm">
                <span>BB Inferior</span>
                <span className="font-medium">—</span>
              </div>
            </div>
          </div>
        </div>
        <div className="col-span-1 lg:col-span-2">
          <div className="rounded-xl border border-border bg-card p-6">
            <h2 className="text-sm font-semibold mb-4">Probabilidades</h2>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Prob. Valorização</span>
                  <span className="font-medium text-green-600">68%</span>
                </div>
                <div className="w-full bg-secondary/50 rounded-full h-2">
                  <div className="bg-green-600 h-2 rounded-full" style={{ width: '68%' }} />
                </div>
              </div>
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Prob. Desvalorização</span>
                  <span className="font-medium text-red-600">32%</span>
                </div>
                <div className="w-full bg-secondary/50 rounded-full h-2">
                  <div className="bg-red-600 h-2 rounded-full" style={{ width: '32%' }} />
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="col-span-1 lg:col-span-2">
          <div className="rounded-xl border border-border bg-card p-6">
            <h2 className="text-sm font-semibold mb-4">Estratégias Compatíveis</h2>
            <ul className="space-y-2">
              <li className="p-3 rounded border border-border/50">
                <span className="font-medium">Momentum de Curto Prazo</span>
                <p className="text-xs text-muted-foreground">Evidências: 142 operações OOS</p>
              </li>
              <li className="p-3 rounded border border-border/50">
                <span className="font-medium">Reversão à Média</span>
                <p className="text-xs text-muted-foreground">Evidências: 89 operações OOS</p>
              </li>
            </ul>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h2 className="text-sm font-semibold mb-4">Explicabilidade</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="p-4 rounded border border-border/50">
            <h3 className="text-xs font-semibold uppercase mb-2">Por que selecionado</h3>
            <p className="text-sm">Momentum confirmado em múltiplos timeframes com volume acima da média.</p>
          </div>
          <div className="p-4 rounded border border-border/50">
            <h3 className="text-xs font-semibold uppercase mb-2">Estratégia acionada</h3>
            <p className="text-sm">Momentum de Curto Prazo — entrada em rompimento de resistência.</p>
          </div>
          <div className="p-4 rounded border border-border/50">
            <h3 className="text-xs font-semibold uppercase mb-2">Fatores de risco</h3>
            <p className="text-sm">Volatilidade acima da média setorial; correlação com Ibovespa 0.78.</p>
          </div>
        </div>
      </div>
    </div>
  )
}
