"""Gera a planilha da tese de valor e extrai o monitoramento agregado P06.

Não requer pacotes externos. Execute: python3 gerar_planilha.py
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def col(n: int) -> str:
    answer = ""
    while n:
        n, remainder = divmod(n - 1, 26)
        answer = chr(65 + remainder) + answer
    return answer


def cell(ref: str, value, style=0, formula: str | None = None, cached=None) -> str:
    attrs = f' r="{ref}"' + (f' s="{style}"' if style else "")
    if formula is not None:
        return f'<c{attrs}><f>{escape(formula)}</f><v>{cached if cached is not None else ""}</v></c>'
    if isinstance(value, (int, float)):
        return f'<c{attrs} t="n"><v>{value}</v></c>'
    return f'<c{attrs} t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'


def sheet_xml(rows: list[list], widths: list[int] | None = None) -> str:
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', f'<worksheet xmlns="{NS}">']
    if widths:
        out.append('<cols>' + ''.join(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>' for i, width in enumerate(widths, 1)) + '</cols>')
    out.append('<sheetData>')
    for r, row in enumerate(rows, 1):
        cells = []
        for c, value in enumerate(row, 1):
            if value is None:
                continue
            style, formula, cached, plain = 0, None, None, value
            if isinstance(value, dict):
                style = value.get('style', 0); formula = value.get('formula'); cached = value.get('cached'); plain = value.get('value', '')
            cells.append(cell(f'{col(c)}{r}', plain, style, formula, cached))
        if cells:
            out.append(f'<row r="{r}">' + ''.join(cells) + '</row>')
    out.append('</sheetData><pageMargins left="0.3" right="0.3" top="0.5" bottom="0.5" header="0.2" footer="0.2"/></worksheet>')
    return ''.join(out)


def write_xlsx(path: Path, sheets: list[tuple[str, list[list], list[int]]]) -> None:
    work_sheets = ''.join(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>' for i, (name, _, _) in enumerate(sheets, 1))
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{NS}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{work_sheets}</sheets><calcPr calcId="191029" fullCalcOnLoad="1" forceFullCalc="1"/></workbook>')
    rels = ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets)+1))
    rels += '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="1"><numFmt numFmtId="164" formatCode="R$ #,##0.00;[Red]-R$ #,##0.00"/></numFmts><fonts count="2"><font><sz val="10"/><name val="Aptos"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Aptos Display"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF0B3A5B"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/><xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="10" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs></styleSheet>'''
    content = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">', '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', '<Default Extension="xml" ContentType="application/xml"/>', '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>', '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    content.extend(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(sheets)+1))
    content.append('</Types>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ''.join(content))
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr('xl/workbook.xml', workbook)
        z.writestr('xl/_rels/workbook.xml.rels', f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        z.writestr('xl/styles.xml', styles)
        for i, (_, rows, widths) in enumerate(sheets, 1):
            z.writestr(f'xl/worksheets/sheet{i}.xml', sheet_xml(rows, widths))


def currency(value: float) -> dict:
    return {'value': value, 'style': 2}


def percent(value: float) -> dict:
    return {'value': value, 'style': 3}


def formula(text: str, cached: float, style=2) -> dict:
    return {'value': '', 'formula': text, 'cached': cached, 'style': style}


def make_value_workbook() -> None:
    title = [{'value': 'TESE DE VALOR — GRUPO MERIDIANO | SEMANA 10', 'style': 1}]
    scenario_rows = title + [[], ['Premissas de eficiência e três cenários'], ['Alavanca', 'Base mensal', 'Conservador', 'Base', 'Acelerado', 'Economia conservadora', 'Economia base', 'Economia acelerada']]
    levers = [
        ('P01 — reduzir contexto variável do SAC', 95125, .30, .50, .60),
        ('P03 — rotear etapas simples a modelo menor', 119350, .20, .35, .45),
        ('P05 — consolidar assinaturas individuais', 46200, .30, .50, .70),
        ('X1 — desligar/alocar nuvem sem dono', 85000, .60, 1.00, 1.00),
    ]
    for index, (name, base, cons, normal, accelerated) in enumerate(levers, 5):
        scenario_rows.append([name, currency(base), percent(cons), percent(normal), percent(accelerated), formula(f'B{index}*C{index}', base*cons), formula(f'B{index}*D{index}', base*normal), formula(f'B{index}*E{index}', base*accelerated)])
    scenario_rows += [
        ['Economia mensal verificável', None, None, None, None, formula('SUM(F5:F8)', 117267.5), formula('SUM(G5:G8)', 197435), formula('SUM(H5:H8)', 228122.5)],
        ['Economia anual verificável', None, None, None, None, formula('F9*12', 1407210), formula('G9*12', 2369220), formula('H9*12', 2737470)],
        ['Custo anual estrutura central', None, None, None, None, currency(1200000), currency(1400000), currency(1600000)],
        ['Implantação única em 2027', None, None, None, None, currency(800000), currency(800000), currency(800000)],
        ['Resultado líquido acumulado em 3 anos', None, None, None, None, formula('F10*3-F11*3-F12', -178370), formula('G10*3-G11*3-G12', 2107660), formula('H10*3-H11*3-H12', 2612410)],
        [], ['Leitura:', 'A economia é meta de eficiência verificável por fatura e consumo; não inclui R$ 141,38 mi/ano de benefícios declarados sem contrafactual.']
    ]
    assumptions = title + [[], ['Premissa', 'Valor / regra', 'Tratamento'],
        ['Custo total de agosto/2026', currency(519425), 'Apêndice E1; anualizado em R$ 6.233.100.'],
        ['P01', 'R$ 95.125 como parcela variável de R$ 107.125/mês', 'Estimativa explícita: total menos aproximadamente R$ 12 mil fixos.'],
        ['P03', 'Economia de 20% / 35% / 45%', 'Hipótese de roteamento; validar por custo/pedido e qualidade.'],
        ['P05', '420 assentos × R$ 110 = R$ 46.200/mês', 'Redução por catálogo corporativo e controle de compra.'],
        ['X1', 'R$ 85.000/mês', 'Desligamento ou alocação. Só parcela desligada vira economia.'],
        ['Estrutura central', 'R$ 1,2 mi / R$ 1,4 mi / R$ 1,6 mi por ano', 'Envelope de gestão. Não é dado fornecido pelo case.'],
        ['Implantação 2027', 'R$ 800 mil', 'Transição P03/P04, custos e avaliação; liberado por entregável.'],
        ['Benefícios declarados', currency(141377160), 'Excluídos da tese inicial até certificação pela Controladoria.']]
    costs = title + [[], ['Código', 'Iniciativa', 'Unidade', 'Custo mensal agosto', 'Custo anualizado', 'Destino de custo 2027', 'Tratamento'],
        ['P01', 'Agente de SAC', 'Digital', currency(107125), formula('D5*12', 1285500), 'Digital', 'Corrigir e medir'],
        ['P02', 'Recompra', 'Digital', currency(17794), formula('D6*12', 213528), 'Digital', 'Controle aleatório'],
        ['P03', 'Agente de atrasos', 'Logística', currency(119350), formula('D7*12', 1432200), 'Logística', 'Internalizar'],
        ['P04', 'App de escala', 'Lojas', currency(600), formula('D8*12', 7200), 'Lojas', 'Migrar e proteger'],
        ['P05', 'Assinaturas individuais', 'Lojas e corporativo', currency(46200), formula('D9*12', 554400), 'Unidades usuárias', 'Desligar/substituir'],
        ['P06', 'Crédito a sellers', 'Serviços Financeiros', currency(35000), formula('D10*12', 420000), 'Serviços Financeiros', 'Recalibrar/revisão humana'],
        ['P07', 'Antifraude SaaS', 'Serviços Financeiros', currency(95000), formula('D11*12', 1140000), 'Serviços Financeiros', 'Buy e medir'],
        ['P08', 'Assistente de RH', 'Corporativo', currency(13356), formula('D12*12', 160272), 'Corporativo', 'Manter sem ampliar'],
        ['X1', 'Nuvem sem dono', 'Não atribuído', currency(85000), formula('D13*12', 1020000), 'Central temporário', 'Desligar ou alocar'],
        ['Total', '', '', formula('SUM(D5:D13)', 519425), formula('SUM(E5:E13)', 6233100), '', '']]
    make_buy = title + [[], ['P07 ANTIFRAUDE — DECISÃO MAKE OR BUY'], [], ['Critério', 'Buy até ago/2028', 'Build agora', 'Decisão'],
        ['Contrato e custo afundado', 'Contrato de 36 meses com multa; R$ 95 mil/mês', 'Duplica custo antes de sair do contrato', 'Buy'],
        ['Evidência de desempenho', 'Só painel do fornecedor; precisa medição própria', 'Não há dados rotulados e benchmark interno', 'Medir antes'],
        ['Tempo e capacidade', 'Operação já ativa', 'Exige dados, engenharia, MLOps e operação antifraude', 'Buy'],
        ['Controle e explicabilidade', 'Limitados pelo fornecedor; medição independente exigida', 'Maior controle, porém só se atingir desempenho e TCO', 'Preparar opção'],
        ['Portão março/2028', 'Renegociar, trocar ou renovar com métricas próprias', 'Piloto apenas se igualar/superar desempenho e TCO', 'Comitê decide com dados'],
        [], ['Decisão formal', 'Manter buy até a janela contratual. Criar benchmark com revisão humana em 2027; não assumir custo de build sem dados, pessoas e TCO comprovados.']]
    roadmap = title + [[], ['Período', 'Entregável', 'Dono', 'Portão'],
        ['Nov–dez/2026', 'Inventário, cofre, P04 e P03 transferidos, P01 sem reembolso autônomo, P06 em revisão humana.', 'Marina / CIO / diretores', 'Risco imediato contido'],
        ['2027', 'FinOps, plataforma referência, controle de valor, P01 Portão 1, P06 recalibrado.', 'Hub-and-spoke', 'Economia certificada'],
        ['2028', 'Escala seletiva, catálogo corporativo, benchmark P07 e decisão make-or-buy.', 'Comitê de IA', 'Tranche 2 e TCO'],
        ['2029', 'Otimização e desinvestimento; planejamento anual com valor realizado.', 'CEO / CFO / Marina', 'Valor e risco sustentados']]
    write_xlsx(HERE / 'tese-valor-3-cenarios.xlsx', [('Cenarios', scenario_rows, [42, 17, 15, 15, 15, 21, 18, 21]), ('Premissas', assumptions, [28, 52, 54]), ('Custos_Alocacao', costs, [10, 25, 23, 19, 19, 25, 28]), ('Make_or_Buy_P07', make_buy, [28, 47, 47, 18]), ('Roadmap', roadmap, [18, 60, 24, 22])])


def cell_value(cell_node, shared: list[str]) -> str:
    value = cell_node.find(f'{{{NS}}}v')
    if value is None:
        return ''
    answer = value.text or ''
    return shared[int(answer)] if cell_node.attrib.get('t') == 's' else answer


def extract_monitoring_csv() -> None:
    source = HERE.parent / 'Apêndices' / 'Apendice_F1_Monitoramento_modelo_credito.xlsx'
    with zipfile.ZipFile(source) as z:
        shared_root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        shared = [''.join(item.text or '' for item in node.iter(f'{{{NS}}}t')) for node in shared_root]
        workbook = ET.fromstring(z.read('xl/workbook.xml'))
        rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        targets = {rel.attrib['Id']: rel.attrib['Target'] for rel in rels}
        sheets = workbook.find(f'{{{NS}}}sheets')
        chosen = next(sheet for sheet in sheets if sheet.attrib['name'].lower() in {'resultados', 'resultados '})
        target = targets[chosen.attrib[f'{{{REL}}}id']]
        root = ET.fromstring(z.read('xl/' + target))
        data = []
        for row in root.findall(f'.//{{{NS}}}sheetData/{{{NS}}}row'):
            row_data = {}
            for c in row.findall(f'{{{NS}}}c'):
                match = re.match(r'([A-Z]+)', c.attrib['r'])
                row_data[match.group(1)] = cell_value(c, shared)
            data.append(row_data)
    # Mantém a série de resultados como evidência de monitoramento, com cabeçalhos legíveis.
    output = HERE / 'monitoramento-p06-2025-2026.csv'
    columns = sorted({key for row in data for key in row})
    with output.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        writer.writeheader(); writer.writerows(data)


if __name__ == '__main__':
    make_value_workbook()
    extract_monitoring_csv()
    print('Gerados: tese-valor-3-cenarios.xlsx e monitoramento-p06-2025-2026.csv')
