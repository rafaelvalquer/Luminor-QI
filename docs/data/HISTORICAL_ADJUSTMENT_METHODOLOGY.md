# Historical Adjustment Methodology (V7.4)

## Princípios
1. Nunca sobrescrever RAW (COTAHIST original imutável).
2. Ajuste de CAPITAL apenas com eventos CONFIRMADOS; proventos são fluxo separado
   (total_return), sem dupla contabilização.
3. Point-in-time: séries retrospectivamente ajustadas são para análise descritiva;
   simulação/ordens usa preço real + ajuste de posições/patrimonio no MotorExecucao.
   Evento futuro não altera sinais/ordens passados (testado).
4. Preservação de patrimônio: desdobramento/grupamento/bonificacao não criam/destrói
   valor sem variação real de mercado (testado: WEGE3 2x, SAPR4 3x, grupamento 10→1, bonus 30%).
5. OHLC ajustado coerente (open/high/low/close /F; volume negociado ajustado na
   direção inversa ao preço; volume financeiro preservado; FATCOT do COTAHIST NÃO é
   fator de evento corporativo; quantidade negociada ≠ circulante).
6. Múltiplos eventos: composição por produto; idempotência; mesmo dia/sequência.
7. Fracoes, ticker changes, incorporação/fusão/cisão: tratamentos específicos.

## Pipeline
RAW → NORMALIZAÇÃO (formato/unidades/calendario/identificacao) → identificação de
instrumentos → EVENTOS (confirmados) → AJUSTES (capital) → VALIDACAO (preservacao,
idempotencia, PIT, quarentena) → PUBLICAÇÃO (versionado, hashes, checkpoint, escrita
atomica, rollback). Reprocessa-se apenas o afetado (incremental).

## Detecção vs confirmação
- Detector (MAD/quantis/ratios de fator comuns/gating de plausibilidade) gera HIPÓTESES.
- Confirmação documental (B3/CVM/companhias) com fator, datas, hash, fonte → CONFIRMADO.
- Sem confirmação: PENDENTE/QUARENTENA; não ajusta; não remove retornos legítimos;
  não usa winsorização como substituto.

## Validação cruzada
Comparar séries ajustadas com referências independentes (provenientes/provedores),
aceitando diferenças de convenção de reinvestimento/tributacao; reconciliação
patrimonial (qtd antes/depois, caixa, direitos, fracoes, patrimonio consolidado);
classificação por ativo/periodo (VALIDADO / PARCIAL / PENDENTE / INCONSISTENTE /
QUARENTENA / FONTE INDISPONIVEL) + indicador de cobertura. Ausência de eventos
registrados ≠ prova de ausência de eventos.
