# FUNDAMENTAL_DATA_MODEL.md — Modelo de dados fundamentalistas (V7 / Fase 1)

## 1. Fontes
CVM: CAD (cadastro), DFP (documentos financeiros padronizados), ITR (trimestral),
FRE (referência), IPE (periódico/eventual). Relações com investidores, dados B3
autorizados, fontes complementares legítimas. Verificar licença/uso comercial;
não contornar restrições.

## 2. Entidade: companhia / instrumento
- empresa (nome, CNPJ, código CVM, setor/subsetor, situação)
- instrumento (ticker, tipo ação, especie, ISIN, emissor, datas/listings/delistings)
- relação instrumento↔companhia (histórica, incl. mudanças de ticker/ISIN/espécie)

## 3. Entidade: documento / versão
- documento (tipo DFP/ITR/FRE/IPE, forma, instance, period, data de assinatura/envio)
- versão (número, é reapresentação?, data da versão, hash)
- preservar todas as versões; não substituir retrospectivamente.

## 4. Entidade: item contábil (Fundamento)
Campos obrigatórios para PIT estrito:
- ativo, CNPJ, código CVM, setor, conta (linha), valor, unidade (mil/normal),
  período (ex.: 2024Q1/2024L), data_referencia (fim do período),
  data_publicacao (divulgação), data_disponibilizacao (provedor, >= publicação),
  fonte, documento, versão (n/reapresentação/hash), metadados.
Regras: disponibilização >= publicação; dado sem ambas as datas → QUARENTENA
(STRICT); não usar antes da disponibilização; um registro pode ter várias versões.

## 5. Indicadores derivados (setor-aware)
Definições contábeis documentadas; não aplicar industriais a bancos/seguradoras.
- Bancos: ROE, ROA, margem financeira, cobertura de adequação de capital, NPL,
  liquidez, CET1. Sem dívida bruta/Líquida/EBITDA industrial.
- Seguradoras: ROE/ROA, margem de underwriting, cobertura de resgates, liquidez,
  solvência.
- Industriais/energia/telecom/imobiliário: ROE/ROA/ROIC, margens (liq/op/
  EBITDA), dívida líquida/EBITDA, cobertura de juros, liquidez corrente,
  crescimento, conversão lucro→caixa.
Valores ausentes → None (não zero); indicador indisponível → omitido/N/A.

## 6. Point-in-time (consumidor)
- obter_fundamentos_disponiveis(ativo, ts)
- obter_demonstracao_vigente(empresa/ativo, ts, conta?) → vigente por
  (conta, período): maior referência/versão disponível até ts.
- obter_historico_point_in_time(ativo, conta, ts) → todas versões disponíveis.
Reimplementado em `core/fundamental/pit_store.py` sobre `PointInTimeManager`
(STRICT). Testes adversariais: divulgação futura não altera passado;
reapresentação preservada no histórico; sem procedência → quarentena.

## 7. Normalização/fatores (Fase 3/4)
Sobre os indicadores: rankings/percentis/z robusto/MAD/winsor/setor/histórico,
neutralização tamanho/setor, ausentes tratados; só dados disponíveis em ts;
preservar extremos legítimos; registrar original vs transformado.

## 8. Cobertura e qualidade
Registrar por fonte/empresa/indicador: cobertura temporal, missing, inconsistências
(contas anômalas, sinais, unidades), duplas, versões. Auditoria manual de amostras
(CAMP-A). Hash/versionamento.
