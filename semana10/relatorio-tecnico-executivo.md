# RELATÓRIO TÉCNICO EXECUTIVO — MLOPS P06

| | |
|---|---|
| **Para** | Comitê de IA e Comitê Executivo do Grupo Meridiano |
| **De** | Marina Toledo, Head de IA, com TI e Serviços Financeiros |
| **Data** | 20 de dezembro de 2026 |
| **Escopo** | Modelo de limite de crédito a sellers (P06) e padrão replicável de MLOps |
| **Workflow associado** | `pipeline_mlops_p06_credito.ows` |

## 1. Conclusão técnica e decisão operacional

O P06 não está apto a continuar concedendo ou aumentando limite de forma totalmente automática. O modelo atual é uma regressão logística treinada em jun–ago/2025. Sua AUC caiu de 0,79 para 0,70 em jun/jul de 2026 e fechou agosto em 0,71. No mesmo intervalo, a inadimplência acima de 30 dias cresceu de 3,1% para 6,1% e alcançou 6,6% em junho; o saldo inadimplente passou de R$ 1,19 milhão para R$ 3,89 milhões. A taxa de aprovação permaneceu quase fixa, entre 62% e 63%. A manutenção automática é incompatível com esses sinais.

**Decisão recomendada:** o campeão atual fica em modo de recomendação. Novas propostas com limite, aumento de limite, perfil de risco elevado ou resultado próximo ao corte passam por revisão humana. O candidato para a próxima iteração é uma **regressão logística recalibrada**, por permitir explicação individual, controle de coeficientes e operação mais auditável em crédito. Ela não é promovida até passar na validação temporal, nos critérios de estabilidade e na avaliação regional descritos neste relatório. Random Forest e Gradient Boosting são challengers obrigatórios no workflow e podem substituir a logística somente se superarem os critérios e preservarem explicabilidade operacional.

Esta é uma escolha de governança, não uma alegação de desempenho novo. Os apêndices não fornecem microdados de propostas nem rótulos individuais. Portanto, não seria tecnicamente honesto calcular AUC, ROC, matriz de confusão ou impacto financeiro de novos candidatos como se fossem resultados do case. O arquivo `.ows` contém o pipeline executável, o contrato de dados e os pontos de validação. Os resultados históricos disponíveis são usados como linha de base de monitoramento.

## 2. Dados, linha de base e gestão de performance

A estrutura de dados requerida pelo workflow está em `contrato-dados-p06.csv`. Cada linha representa uma proposta e deve conter data de decisão, `seller_id` pseudonimizado, faturamento, percentual de pedidos atrasados, nota média, peso de frete, tempo de plataforma, estado, limite solicitado, decisão vigente e rótulo de inadimplência em 30 dias. O rótulo deve ter janela de maturação explícita; propostas ainda sem maturação não entram no treino nem na validação.

O modelo de dados incorpora as variáveis já usadas pelo P06. O estado não pode ser usado como atalho não explicado: o workflow permite incluí-lo apenas para monitoramento de equidade e, se permanecer como preditor, exige justificativa documentada, teste de impacto regional e aprovação de DPO/Riscos. O caso mostra que a troca de transportadora afetou atrasos e reduziu a aprovação nos estados afetados; isso torna a variável especialmente sensível a viés de contexto.

| Indicador histórico | Referência | Situação em ago/2026 | Interpretação e gatilho |
|---|---:|---:|---|
| AUC do campeão | 0,79 em set/2025 | 0,71 | Queda de 0,08: revalidação e recalibração obrigatórias; promoção bloqueada. |
| Inadimplência >30 dias | 3,1% em set/2025 | 6,1%; pico 6,6% | Investigar corte, distribuição e política de crédito; limite novo sob revisão humana. |
| Saldo inadimplente | R$ 1,19 mi | R$ 3,89 mi | R$ 2,69 mi acima da referência observada; não é impacto causal atribuído ao modelo. |
| Aprovação | 62–63% | 62–63% | Corte aparentemente estático; revisar limiar contra perda esperada. |
| PSI de atrasos | limiar crítico >0,25 | 0,95 em mar; 0,18 em ago | Drift grave em março; atenção persistente em agosto. |
| PSI de nota média | limiar crítico >0,25 | 0,336 em mar | Drift grave no período de crise logística. |

O monitoramento opera em dois horizontes. **Mensalmente**, acompanha taxa de aprovação, AUC quando os rótulos amadurecem, PSI, inadimplência, saldo, taxa de revisão humana, tempo de decisão e diferenças por região. **A cada três meses**, executa revalidação fora do tempo, recalibração, teste de estresse em meses de crise logística e revisão de limiar. A cada seis meses, Riscos e DPO revisam a necessidade, a proporcionalidade e o efeito da variável regional.

## 3. Pipeline, baseline e critérios formais de escolha

O workflow Orange segue o fluxo: **File → Select Columns → Impute → Preprocess → Constant / Logistic Regression / Random Forest / Gradient Boosting → Test & Score → Confusion Matrix e ROC Analysis**. A saída da regressão logística é enviada a **Save Model** somente após a aprovação formal. A validação deve respeitar o tempo: treino em meses maduros, validação cruzada estratificada apenas dentro da janela de treino e teste final fora do tempo nos três a seis meses seguintes. Um split aleatório de todo o histórico é proibido, pois vazaria o efeito da crise de logística para treino e teste.

| Critério | Métrica e regra de promoção | Alinhamento ao modelo de dados |
|---|---|---|
| Discriminação | AUC no teste fora do tempo ≥ 0,75 e não inferior ao campeão por mais de 0,02. | Ordena propostas por risco, sem confundir ranking com decisão final. |
| Calibração | Curva de calibração e Brier não pioram mais de 10% versus campeão; probabilidade prevista deve acompanhar default observado por decil. | O limite de crédito precisa de probabilidade confiável, não só ordenação. |
| Perda e capacidade | Menor perda esperada no limiar que mantém capacidade de revisão humana; relatar precision, recall e falsos negativos. | A decisão é prescritiva e limitada pela operação, não maximização abstrata de AUC. |
| Estabilidade | PSI ≤0,10 estável; 0,10–0,25 alerta; >0,25 bloqueia promoção até diagnóstico. | As variáveis de atraso e nota já apresentaram mudança material. |
| Equidade e explicação | Diferença de aprovação e de falsos negativos entre regiões investigada; explicação individual disponível. | Estado e atraso podem refletir falha operacional da própria empresa. |
| Operação | Latência, logs, versão, rollback e cobertura de dados aprovados. | Sem rastreabilidade, não há correção nem defesa de decisão automatizada. |

O baseline **Constant** é obrigatório. Para classificação binária, ele sempre prevê a classe majoritária e estabelece referência de acurácia enganosa, com AUC esperada de 0,50. O baseline não é um modelo elegível para produção. A comparação correta privilegia AUC, curva ROC, recall de inadimplentes e perda esperada, e não apenas acurácia, pois o evento de default é minoritário.

## 4. Resultado prescritivo e impacto financeiro

O resultado prescritivo não é “aprovar ou recusar” por um único corte. Para cada proposta, o modelo produz uma probabilidade de inadimplência, uma versão de modelo, razão explicável e status de qualidade dos dados. O motor de decisão aplica três faixas após calibração: **risco baixo**, dentro da política de limite; **zona cinzenta**, revisão humana obrigatória; e **risco alto**, recusa ou limite conservador com explicação e canal de contestação. O limiar numérico será escolhido depois da validação fora do tempo, pela perda esperada e capacidade de revisão, e ficará versionado no registry. O modelo nunca recusa automaticamente uma solicitação de seller pessoa física sem possibilidade de revisão humana.

A quantificação disponível é de **deterioração observada**, não de benefício gerado: o saldo inadimplente aumentou R$ 2,69 milhões entre a referência de set/2025 e ago/2026. Esse número é um teto de atenção para o plano de recuperação, não uma economia prometida. A ficha de valor do P06 deve apurar, mensalmente, perda esperada aprovada, perda realizada, margem/receita, custo de revisão e taxa de aprovação. O impacto financeiro certificado será a diferença contra política de crédito e grupo de revisão pareado, descontados custo de operação e mudança de mix. Nenhum dos R$ 15,6 milhões de benefício declarado entra na tese de valor até essa apuração.

## 5. Riscos, operação e MLOps contínuo

| Risco ou dificuldade | Evidência do case | Controle operacional |
|---|---|---|
| Drift de dados e de contexto | PSI de atrasos chegou a 0,95; nota média, 0,336. | Alertas mensais; congelar promoção com PSI >0,25; retreino só com diagnóstico e aprovação. |
| Degradação de performance | AUC caiu de 0,79 para 0,70/0,71. | Revalidação trimestral; rollback se AUC cair ≥0,05 ou critério de perda falhar. |
| Viés regional | Aprovação de perfis comparáveis variou de 67% (Sul/Sudeste) a 39% (Norte); estados afetados caíram a 43–45%. | Métricas por região, revisão de variável estado, análise contrafactual e canal de revisão. |
| Decisão sem explicação | Recusas não eram explicadas; pedido de junho sem resposta. | Razões registradas, decisão humana em alto impacto e SLA para contestação. |
| Rótulo tardio e qualidade | Default só amadurece após a decisão; dados vêm de sistemas distintos. | Data de corte, teste de completude, exclusão de registros imaturos e reconciliação mensal. |
| Dependência operacional | Não havia gatilhos de retreino nem registro formal de versão. | Git para código/dados de referência, registry, feature schema, logs de inferência e rollback. |

Uma atualização é permitida em dois caminhos: retreino trimestral planejado, após maturação de rótulos; ou gatilho extraordinário, quando PSI >0,25, queda de AUC ≥0,05, aumento de inadimplência fora da tolerância aprovada ou sinal de viés. Em ambos, o candidato precisa repetir os testes fora do tempo, documentação e aprovação. O rollback restaura a combinação anterior de dados de referência, código, modelo, limiar e política de decisão; a reversão é registrada e acompanha revisão humana reforçada.

## 6. Governança: equipe dedicada versus Agentic AI embarcada

O portfólio exige uma célula humana dedicada. A recomendação é um núcleo central de MLOps com engenheiro de ML/LLM, engenheiro de plataforma, analista de dados/qualidade, analista de valor e participação de Riscos/DPO. No P06, a unidade é dona da política de crédito; TI é dona de plataforma, identidade e observabilidade; a área central é dona do padrão de modelo, do registry e do portão de promoção; Riscos/DPO aprovam decisões de alto impacto.

**Agentic AI embarcada é recomendada como copiloto, não como controlador.** Ela pode gerar rascunhos de data-quality checks, resumir alertas de drift, comparar metadados de versões, abrir tickets e preparar relatórios mensais. Ela não pode aprovar promoção, alterar limiar, retreinar, liberar crédito ou encerrar incidente sem responsável humano. Seu acesso deve ser somente leitura aos dados necessários, com logs, revisão de saída, segregação de ambiente e proibição de dados pessoais em contexto não homologado.

A combinação reduz carga operacional sem terceirizar accountability: a equipe dedicada assina as decisões de modelo; o agente acelera tarefas repetitivas auditáveis. A meta de 2027 é que 90% dos modelos ativos tenham dono, versão, avaliação, monitoramento e plano de rollback registrados. A meta não é automatizar a governança, mas tornar sua execução contínua e verificável.

<!-- pagebreak -->

## Anexo 1. Protocolo de execução do workflow Orange

1. Exportar microdados pseudonimizados e maduros, conforme `contrato-dados-p06.csv`; não incluir CPF, razão social ou qualquer identificador direto.
2. Separar treino por tempo e reservar os 3–6 meses mais recentes com rótulo maduro como teste fora do tempo.
3. No Orange, definir `default_30d` como alvo e manter `estado` inicialmente como meta/monitoramento; executar versão sem estado e versão justificada com estado.
4. Rodar Constant, Logistic Regression, Random Forest e Gradient Boosting em validação estratificada dentro do treino; registrar parâmetros, dados e data de execução.
5. Avaliar os candidatos no teste fora do tempo; guardar AUC, matriz de confusão, ROC, calibração, métricas por região e capacidade de revisão.
6. Submeter a ficha de promoção. Só então salvar o modelo vencedor no registry e publicar em modo sombra antes de decisão assistida.

## Anexo 2. Critérios de suspensão e rollback

| Evento | Ação imediata | Dono da decisão |
|---|---|---|
| PSI >0,25 em variável relevante | Bloquear promoção e iniciar diagnóstico. | Head de IA + dono técnico |
| AUC cai ≥0,05 contra versão aprovada | Modo recomendação, revisão humana e revalidação. | Head de IA + Serviços Financeiros |
| Diferença regional material sem explicação | Suspender uso da variável suspeita e revisar decisões. | DPO/Riscos + Serviços Financeiros |
| Erro de dados, vazamento ou versão não rastreável | Parar inferência automática e restaurar versão estável. | CIO + Head de IA |
| Contestação não respondida em SLA | Revisão humana e correção de processo. | Serviços Financeiros |
