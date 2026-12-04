# Entrega — Semana 10 | Grupo Meridiano

## Arquivos para submissão

| Artefato | Arquivo | Finalidade |
|---|---|---|
| Negócios | `plano-escala-3-anos.pdf` e `.docx` | Plano executivo de escala, com anexo técnico-financeiro. |
| Negócios | `tese-valor-3-cenarios.xlsx` | Planilha de premissas, custos, cenários e decisão make-or-buy. |
| Tecnologia | `relatorio-tecnico-executivo.pdf` e `.docx` | Relatório técnico de MLOps do P06 (crédito a sellers). |
| Tecnologia | `pipeline_mlops_p06_credito.ows` | Workflow Orange para preparação, baseline, candidatos, validação e monitoramento. |
| Tecnologia | `contrato-dados-p06.csv` | Esquema de entrada esperado pelo workflow. |
| Tecnologia | `monitoramento-p06-2025-2026.csv` | Série mensal consolidada usada para gestão de performance. |

## Limite conhecido dos dados

Os apêndices fornecidos não incluem microdados de propostas de crédito nem rótulos individuais de inadimplência. Por isso, o `.ows` contém o fluxo integral e o contrato de dados, mas não declara métricas de candidatos como se tivessem sido calculadas. O relatório usa os resultados agregados reais disponíveis para monitorar o modelo em produção e define o protocolo de validação que deve ser executado quando os microdados forem disponibilizados.

## Geração dos documentos

Execute `python3 build.py` dentro desta pasta. O gerador produz HTML, DOCX e PDF a partir dos dois arquivos Markdown e informa a contagem de páginas do corpo e do anexo.
