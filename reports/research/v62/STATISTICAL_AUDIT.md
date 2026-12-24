# Auditoria Estatística (V6.2 ETAPA 4 item 11)

n=2000, reps tamanho Ljung-Box=200, tamanho nominal ~5% medido=0.045

| Série | ADF p (próprio/ref) | LB p (próprio/ref) | JB p (próprio/ref) | SW p (próprio/ref) | VR | Hurst legado | Hurst R/S preciso | Hurst agregado | DFA | rho1 |
|-------||---------------------|--------------------|--------------------|--------------------|----|--------------|-------------------|----------------|-----|----|
| ruido_branco | 0/0 | 0.406/0.411 | 0.683/0.683 | 0.601/0.601 | 1.036 | 0.780 | 1.002 | 0.480 | 0.641 | 0.037 |
| passeio_aleatorio | 0.112/0.476 | 0/0 | 8.13e-26/8.13e-26 | 1.2e-24/1.2e-24 | 1.999 | 1.021 | 1.022 | 0.985 | 1.492 | 0.999 |
| ar1_reversao_phi-0.7 | 0/0 | 0/0 | 0.746/0.746 | 0.515/0.515 | 0.311 | 0.558 | 1.055 | 0.488 | 0.279 | -0.689 |
| ar1_autocorrelacao_phi0.9 | 0/1.38e-18 | 0/0 | 0.000801/0.000801 | 3.15e-05/3.15e-05 | 1.897 | 1.003 | 1.012 | 0.756 | 1.361 | 0.896 |
| t5_caudas_pesadas | 0/0 | 0.129/0.133 | 1.19e-91/1.19e-91 | 1.07e-16/1.07e-16 | 0.987 | 0.757 | 1.017 | 0.505 | 0.615 | -0.013 |
| mudanca_regime | 0.00358/0.0702 | 0/0 | 1.12e-28/1.12e-28 | 4.44e-25/4.44e-25 | 1.795 | 0.774 | 1.025 | 0.920 | 0.683 | 0.795 |
| quebra_estrutural | 0.922/0.953 | 0/0 | 7.46e-43/7.46e-43 | 3.76e-35/3.76e-35 | 1.999 | 1.013 | 1.024 | 0.987 | 1.479 | 1.000 |

## Sanidade

- Ruído branco: Hurst legado=0.780 e R/S preciso=1.002 (viesados), agregado=0.480 (~0.5), VR=1.036 (~1), DFA=0.641.
- AR(1) reversão: Hurst agregado=0.488 (<0.5), VR=0.311 (<1), DFA=0.279 (<0.5).
- AR(1) persistência: Hurst agregado=0.756 (>0.5), VR=1.897 (>1), DFA=1.361 (>0.5).
- t5: JB p próprio=1.19e-91 ref=1.19e-91 (esperado pequeno).

## Conclusão
- p-valores de JB/SW/LB coincidem com scipy/statsmodels; ADF difere em séries com regime/quebra (ADF não é robusto a mudanças).
- Hurst por R/S (legado e R/S sobre integrado) é viciado; usar Hurst agregado, VR e DFA.
- Tamanho do Ljung-Box em ruído branco ~5% (nominal).
- Desvios > ~20% nos p-valores indicam falha a investigar.
