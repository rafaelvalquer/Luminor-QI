import { useMarketData } from '@/contexts/MarketDataContext'

export default function DataStatus() {
  const { connected, lastUpdate } = useMarketData()

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Status dos Dados</h1>
      <p className="text-muted-foreground">Provedor, última atualização, atraso e integridade.</p>
      <div className="rounded-xl border border-border bg-card p-6">
        <dl className="space-y-3">
          <div className="flex justify-between">
            <dt className="text-sm text-muted-foreground">Provedor</dt>
            <dd className="text-sm font-medium">Stub (modo desenvolvimento)</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-sm text-muted-foreground">Conexão</dt>
            <dd
              className={`text-sm font-medium ${connected ? 'text-green-600' : 'text-red-600'}`}
            >
              {connected ? 'Conectado' : 'Desconectado'}
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-sm text-muted-foreground">Última atualização</dt>
            <dd className="text-sm font-medium">
              {lastUpdate ? new Date(lastUpdate).toLocaleString('pt-BR') : '—'}
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-sm text-muted-foreground">Atraso conhecido</dt>
            <dd className="text-sm font-medium">— ms</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-sm text-muted-foreground">Integridade</dt>
            <dd className="text-sm font-medium text-green-600">OK</dd>
          </div>
        </dl>
      </div>
    </div>
  )
}
