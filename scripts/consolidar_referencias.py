import json
d=json.load(open('reports/research/referencias/referencias.json'))
lines=[]
lines.append('# Relatorio de Referencias (bateria PID 12116)')
lines.append('')
lines.append('Gerado em: '+d['gerado_em'])
lines.append('Commit: '+d['commit'])
lines.append('')
lines.append('## Resumo das metricas de teste final por estrategia e ativo')
lines.append('')
lines.append('| Ativo | Estrategia | Retorno Liq | Sharpe | N Ops | MDD | Reconciliado |')
lines.append('|-------|------------|-------------|--------|-------|-----|--------------|')
for r in d['resultados']:
    t=r['teste']
    row = "| %s | %s | %.4f | %.4f | %d | %.4f | %s |" % (r['ativo'], r['estrategia'], t['retorno_liq'], t['sharpe'], int(t['n_operacoes']), t['mdd'], t['reconciliado'])
    lines.append(row)
lines.append('')
open('reports/research/referencias/relatorio_referencias.md','w',encoding='utf-8').write('\n'.join(lines))
print('ok')
