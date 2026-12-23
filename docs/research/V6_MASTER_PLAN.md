# LUMINOR QI — QUANTITATIVE DISCOVERY LAB V6

Plano mestre de pesquisa matemática, estatística e descoberta de novas estratégias financeiras.

Versão recebida: 2026-12-23. Fonte: diretriz V6 do usuário.

## 1. Missão

Equipe multidisciplinar de pesquisa quantitativa (matemáticos aplicados, estatísticos, físicos de sistemas complexos, econometristas, engenheiros de software quantitativo, especialistas em ML, pesquisadores de algoritmos evolutivos, gestores de risco, analistas quantitativos).

Objetivo: descobrir vantagens estatísticas reais no comportamento das ações brasileiras (B3), utilizando o máximo de conhecimento matemático e científico aplicável.

Não se limitar a otimizar indicadores técnicos existentes. Desenvolver novas abordagens, novas variáveis, novos modelos matemáticos e novas estratégias operacionais.

Objetivo não é encontrar estratégias que funcionem apenas no passado, mas identificar relações com capacidade de generalização para períodos futuros desconhecidos.

## 2. Mudança de paradigma

Pesquisas anteriores concentraram-se em RSI, MACD, médias móveis, Bollinger Bands, momentum e combinações de indicadores convencionais. Continuam como referências de controle, mas não limitam o espaço de descoberta.

Investigar o mercado como sistema: dinâmico, estocástico, não estacionário, adaptativo, multivariável, parcialmente observável, dependente de contexto, sujeito a mudanças estruturais.

Hipótese central: diferentes mecanismos podem explicar o comportamento dos preços em diferentes condições. Não assumir estratégia vencedora universal.

## 3. Restrições obrigatórias

- Manter suspensas pesquisas exclusivamente relacionadas a benchmarks e performance.
- Usar CPU convencional, sem dependência de GPU (Ryzen 9 5950X disponível).
- Reaproveitar infraestrutura existente.
- Usar dados históricos reais.
- Usar exclusivamente o MotorExecucao como fonte de verdade financeira.
- Preservar resultados negativos.
- Não utilizar informações futuras (sem look-ahead bias).
- Não reduzir critérios científicos para aprovar estratégias.
- Não reutilizar testes finais para otimização.
- Não inventar métricas.
- Não promover estratégias sem evidências suficientes.
- Não executar operações financeiras reais nesta fase.
- Corrigir problemas de infraestrutura somente quando comprometerem a validade ou execução das pesquisas.

## FASE 1 — REVISÃO CIENTÍFICA E FUNDAMENTAÇÃO

### 4. Pesquisa bibliográfica

Pesquisa aprofundada em artigos científicos, livros técnicos, trabalhos acadêmicos e implementações open source (arXiv, SSRN, Google Scholar, Journal of Finance, Journal of Financial Economics, Quantitative Finance, Journal of Financial Econometrics, Journal of Financial Data Science, SIAM, IEEE, NBER).

Pesquisadores: Marcos López de Prado, Andrew Lo, Robert Engle, Clive Granger, Robert Shiller, Eugene Fama, Kenneth French, Benoit Mandelbrot, James Hamilton, Ernest Chan, John Bollinger, David Bailey, Campbell Harvey.

Bibliotecas: NumPy, SciPy, Statsmodels, Scikit-learn, Arch, PyWavelets, Hmmlearn, Ruptures, PyKalman, Optuna, LightGBM, XGBoost, SymPy.

Verificar licenças e compatibilidade comercial antes de incorporar código externo.

Para cada abordagem registrar: referência científica verificável, DOI/link, fundamento matemático, hipótese financeira, dados necessários, limitações conhecidas, riscos de sobreajuste, custo computacional, possibilidade de aplicação na B3, experimento necessário.

Não inventar referências bibliográficas.

Entregável: docs/research/SCIENTIFIC_RESEARCH_CATALOG.md

## FASE 2 — MATEMÁTICA E ESTATÍSTICA DO MERCADO

### 5. Estatística descritiva e distribuições

Distribuição dos retornos, assimetria, curtose, caudas pesadas, Gaussiana, Student-t, assimétricas, empíricas, Extreme Value Theory, Generalized Pareto Distribution, quantis condicionais, outliers, momentos superiores.

Pesquisar se comportamentos extremos apresentam probabilidades condicionais de continuação ou reversão.

Estratégias baseadas em: desvios estatísticos robustos, z-score convencional, z-score robusto, mediana, MAD, percentis históricos, distância de distribuições condicionais, identificação de eventos extremos.

Não assumir normalidade dos retornos sem testar.

### 6. Probabilidade condicional e inferência bayesiana

Estimar: probabilidade de alta/baixa/lateralização, probabilidade de atingir retorno, probabilidade de atingir stop antes do alvo, distribuição esperada do retorno futuro, expectativa matemática líquida.

Teorema de Bayes, atualização bayesiana sequencial, distribuições a priori e a posteriori, Beta-Binomial, regressão logística bayesiana, modelos hierárquicos, inferência probabilística, modelos de sobrevivência, First Passage Probability, Hazard Rate.

Hipótese exemplo: P(retorno futuro positivo | volatilidade, tendência, volume, regime, comportamento histórico).

Não usar probabilidades sem calibração. Avaliar: Brier Score, Log Loss, Reliability Diagrams, Calibration Error, discriminação probabilística, expectativa financeira após custos.

### 7. Séries temporais e econometria

Autocorrelação, ACF parcial, AR, MA, ARMA, ARIMA, SARIMA, ARIMAX, VAR, VECM, cointegração, causalidade de Granger, modelos de espaço de estados, filtro de Kalman, modelos de parâmetros variantes no tempo, regressão dinâmica.

Pesquisar previsibilidade de retornos, volatilidade e mudanças de comportamento.

Testes: Augmented Dickey-Fuller, KPSS, Phillips-Perron, Ljung-Box, Variance Ratio, testes de quebra estrutural.

Distinguir relações estatísticas de causais.

### 8. Processos estocásticos

Movimento Browniano, GBM, Ornstein-Uhlenbeck, processos de difusão, Jump Diffusion, processos de Markov, reversão à média, modelos de volatilidade estocástica, processos com mudanças de regime.

Usar como hipóteses aproximadas, nunca como descrições necessariamente verdadeiras.

Estratégias que explorem: velocidade de reversão à média, half-life, distância do equilíbrio estatístico, probabilidade de recuperação, tempo esperado para atingir níveis, relação retorno esperado vs risco.

### 9. Volatilidade e risco dinâmico

ARCH, GARCH, EGARCH, GJR-GARCH, EWMA, volatilidade realizada, Parkinson, Garman-Klass, Rogers-Satchell, Yang-Zhang, Volatility Clustering, volatilidade relativa, volatilidade assimétrica.

Estratégias que adaptem entradas, saídas, exposição, stops, alvos, dimensionamento de posições.

Pesquisar se mudanças na volatilidade possuem valor preditivo para rompimentos, reversões e continuidade de tendências.

## FASE 3 — REGIMES DE MERCADO E SISTEMAS COMPLEXOS

### 10. Identificação de regimes

Market Regime Intelligence Engine.

HMM, Markov Switching Models, Gaussian Mixture Models, clustering, Bayesian Online Change Point Detection, CUSUM, PELT, Change Point Detection, quebras estruturais.

Classificar probabilisticamente regimes: tendência alta/baixa, lateralização, alta/baixa volatilidade, expansão, contração, recuperação, crise, transição de regime.

Classificação usa exclusivamente informações disponíveis no instante da decisão. Sem estados suavizados retrospectivamente como se fossem conhecidos em tempo real.

### 11. Teoria da informação

Entropia de Shannon, Rényi, Permutation Entropy, Sample Entropy, Approximate Entropy, Mutual Information, Conditional Mutual Information, Transfer Entropy, divergência de Kullback-Leibler, Jensen-Shannon Divergence.

Pesquisar níveis de previsibilidade, alterações na organização dos retornos, mudanças de comportamento, redundância entre indicadores, informação adicional de novas variáveis, condições de maior/menor previsibilidade.

Corrigir vieses dos estimadores e validar estabilidade fora da amostra.

### 12. Análise fractal e sistemas não lineares

Expoente de Hurst, DFA, Multifractal DFA, dimensão fractal, Recurrence Quantification Analysis, dependência de longo alcance, dinâmica não linear.

Avaliar se métricas distinguem tendência, reversão, comportamento aleatório, mudanças de regime.

Comparar com séries simuladas sob hipóteses nulas. Descartar métricas sem estabilidade ou valor incremental.

### 13. Processamento digital de sinais

Transformada de Fourier, FFT, Wavelets, DWT, CWT, Singular Spectrum Analysis, filtros adaptativos, filtro de Kalman, Savitzky-Golay causal, decomposição de tendência e ruído, análise espectral, filtros passa-baixa/passa-alta.

Pesquisar componentes dominantes, tendências em múltiplas escalas, mudanças na frequência do comportamento, relação sinal-ruído, movimentos anormais.

Toda transformação causal. Proibir filtros centralizados ou decomposições que usem dados futuros para estimar valores passados.

## FASE 4 — RELAÇÕES ENTRE ATIVOS E FATORES FINANCEIROS

### 14. Análise multivariável

Correlação de Pearson, Spearman, Kendall, correlação dinâmica, parcial, covariância, shrinkage de covariância, Dynamic Conditional Correlation, Copulas, dependência de cauda, PCA, ICA, Factor Analysis.

Relações entre ações do mesmo/diferente setor, índices, commodities, taxas de juros, câmbio, inflação, indicadores econômicos.

### 15. Arbitragem estatística e valor relativo

Pairs Trading, Cointegration Trading, Spread Trading, Statistical Arbitrage, Relative Value, reversão de spreads, desvios entre ativos correlacionados, relações multivariadas de equilíbrio.

Engle-Granger, Johansen, Ornstein-Uhlenbeck, Kalman Filter, Hedge Ratio dinâmico.

Considerar custos, liquidez, aluguel, restrições de venda a descoberto, risco de ruptura. Se infraestrutura não permitir vendas vendidas confiáveis, limitar inicialmente a sinais relativos para posições compradas.

### 16. Estratégias multifatoriais

Fatores: Value, Momentum, Quality, Size, Low Volatility, Profitability, Investment, Earnings Yield, Dividend Yield, Crescimento, Endividamento, Rentabilidade, Força relativa.

CAPM, Fama-French, Carhart, modelos multifatoriais, regressão transversal, ranking relativo, Factor Timing, rotação setorial.

Usar dados fundamentalistas e macroeconômicos somente com fontes legítimas e disponibilidade temporal conhecida. Não preencher dados ausentes com informações futuras.

## FASE 5 — APRENDIZADO DE MÁQUINA

### 17. Modelos supervisionados

Modelos eficientes em CPU: regressão linear, Ridge, Lasso, Elastic Net, regressão logística, GAMs, árvores de decisão, Random Forest, Extra Trees, Gradient Boosting, HistGradientBoosting, LightGBM, XGBoost, SVM, K-NN, Naive Bayes.

Estimar: retorno futuro esperado, probabilidade de retorno positivo, probabilidade de atingir alvo antes do stop, volatilidade futura, risco de perda, probabilidade de mudança de regime, ranking de oportunidades.

Não priorizar acurácia isoladamente. Priorizar expectativa financeira, calibração, estabilidade, desempenho líquido fora da amostra.

### 18. Aprendizado não supervisionado

K-Means, Gaussian Mixture Models, clustering hierárquico, DBSCAN, HDBSCAN, PCA, ICA, Isolation Forest, Local Outlier Factor.

Agrupamentos de ações, estados de mercado, comportamentos recorrentes, anomalias, contextos favoráveis a estratégias.

### 19. Engenharia de atributos

Feature Research Engine com atributos causais e versionados.

Retornos em múltiplos horizontes, retornos ajustados à volatilidade, aceleração, inclinação, curvatura, distância de máximas/mínimas, volume relativo, variações de liquidez, gaps, amplitude intradiária, posição do fechamento dentro do candle, assimetria móvel, curtose móvel, entropia, Hurst, força relativa, correlações móveis, resíduos de regressão, desvios de equilíbrio, probabilidades de regime, fatores fundamentalistas, variáveis macroeconômicas.

Atributos derivados de combinações matemáticas: logaritmos, razões, diferenças, produtos, transformações robustas, interações, normalizações, derivadas discretas, integrações discretas, quantis.

Seleção de atributos: Mutual Information, Permutation Importance, regularização, seleção por estabilidade, análise de redundância, testes de ablação.

Todo scaler, seletor de atributos ou modelo ajustado exclusivamente com dados de treinamento.

### 20. Construção de alvos

Horizontes: 1, 3, 5, 10, 20, 60, 126 pregões.

Forward Returns, retornos excedentes, classificação direcional, Triple Barrier Method, Meta-labeling, Quantile Regression, distribuições condicionais de retorno.

Considerar sobreposição dos rótulos, purging e embargo.

Não usar preço de fechamento para executar operação que dependa de informações conhecidas somente após esse fechamento.

## FASE 6 — DESCOBERTA AUTOMÁTICA DE NOVAS ESTRATÉGIAS

### 21. Programação genética e regressão simbólica

Ampliar motor evolutivo para pesquisar expressões matemáticas e regras estruturais.

Genetic Programming, Symbolic Regression, NSGA-II, NSGA-III, Differential Evolution, CMA-ES, Bayesian Optimization, Optuna TPE, busca aleatória de controle.

Expressões envolvendo retornos, volatilidade, volume, tendência, probabilidades, correlações, fatores, entropia, resíduos estatísticos, estados de mercado.

Operadores: soma, subtração, multiplicação, divisão protegida, logaritmo protegido, raiz protegida, valor absoluto, mínimo, máximo, comparações, regras condicionais, operadores lógicos.

Exemplo hipótese: score = retorno_20 / volatilidade_20 - zscore_volume + probabilidade_regime_alta. Submeter ao mesmo processo científico.

Limitar: profundidade das expressões, quantidade de parâmetros, complexidade, instabilidade numérica, redundância, sensibilidade excessiva. Penalizar complexidade e múltiplas tentativas.

Toda estratégia gerada: interpretável, versionada, reproduzível.

### 22. Estratégias híbridas

Kalman + reversão à média, GARCH + momentum, HMM + seleção de estratégia, Ornstein-Uhlenbeck + volatilidade, entropia + filtro de tendência, wavelets + momentum multiescala, cointegração + hedge dinâmico, regressão logística + meta-labeling, Gradient Boosting + fatores, probabilidade condicional + expectativa matemática, força relativa + regime econômico, programação genética + otimização bayesiana.

Testes de ablação para identificar componentes que agregam valor.

Estratégia complexa substitui simples somente quando demonstra vantagem fora da amostra.

## FASE 7 — MOTOR ADAPTATIVO DE DECISÃO

### 23. Adaptive Strategy Intelligence Engine

Camada de inteligência que seleciona estratégias conforme o contexto.

Recebe: identidade do ativo, setor, estado do mercado, volatilidade, liquidez, tendência, probabilidades, histórico de desempenho das estratégias, correlação entre estratégias, incerteza das estimativas.

Mixture of Experts, Ensemble Learning, Dynamic Model Averaging, Bayesian Model Averaging, Stacking com previsões fora da amostra, Contextual Bandits em ambiente simulado, seleção dinâmica de modelos, ponderação adaptativa.

Selecionar estratégia, combinar estratégias, reduzir exposição, aumentar dentro de limites, aguardar, rejeitar oportunidades, identificar deterioração de desempenho.

Não operar é uma decisão válida.

### 24. Expectativa matemática operacional

Cada oportunidade: probabilidade de ganho, probabilidade de perda, ganho esperado, perda esperada, custos, incerteza, risco de cauda, tempo esperado da operação.

Expectativa líquida considerando toda distribuição possível de resultados.

Expectativa = P(ganho) × ganho médio − P(perda) × perda média − custos.

Operar somente quando expectativa estimada superar margem de segurança pré-definida.

Validar calibração das estimativas fora da amostra.

## FASE 8 — GESTÃO MATEMÁTICA DE RISCO

### 25. Dimensionamento de posições

Fixed Fractional, Volatility Targeting, Fractional Kelly, Risk Parity, Equal Risk Contribution, Minimum Variance, Mean-Variance Optimization, Black-Litterman, Hierarchical Risk Parity, CVaR Optimization, Robust Portfolio Optimization.

Limites conservadores de exposição e concentração.

Não usar Kelly integral baseado em estimativas frágeis.

### 26. Combinação de estratégias

Portfólios de estratégias, não apenas portfólios de ações.

Correlação entre estratégias, diversificação de fontes de retorno, contribuição marginal de risco, alocação dinâmica, diversificação por regime, combinação de horizontes, estratégias complementares.

Avaliar se estratégias individualmente modestas produzem carteira mais robusta.

## FASE 9 — VALIDAÇÃO CIENTÍFICA RIGOROSA

### 27. Correções obrigatórias antes de homologar

Auditar e corrigir: validação dos genomas em todos os caminhos, relações fast < slow, tipagem e limites dos parâmetros, parâmetros exclusivos de cada família, aquecimento causal dos indicadores, separação temporal sem sobreposição, Buy and Hold verdadeiro, eventos corporativos, custos e slippage, reconciliação financeira, chaves de cache, PSR, DSR, PBO, associação de p-valores, correção de múltiplas hipóteses, testes adversariais de look-ahead.

Não usar menor p-valor de outros candidatos como substituição para evidência ausente.

Não homologar candidatos com métricas obrigatórias indisponíveis.

### 28. Metodologia experimental

Walk-forward, Expanding Window, Rolling Window, Nested Temporal Validation, Purged Cross Validation, Embargo, Block Bootstrap, Stationary Bootstrap, Monte Carlo, CSCV, PBO, PSR, DSR, White Reality Check, Hansen SPA.
