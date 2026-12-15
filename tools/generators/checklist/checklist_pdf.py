"""PDF preview. Only product references and strategies are prefilled."""
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    Frame, PageTemplate, NextPageTemplate, KeepTogether, PageBreak, Paragraph, BaseDocTemplate, Spacer, Table, TableStyle,
)

INK = HexColor("#142F48")
BLUE = HexColor("#005FAC")
TEAL = HexColor("#006E69")
LINE = HexColor("#BCCDD9")
MARGIN = 26
WIDTH = A4[0] - 2 * MARGIN


def label(text, size=9, color=INK, bold=False):
    return Paragraph(text, ParagraphStyle(
        "cell", fontName="Helvetica-Bold" if bold else "Helvetica",
        fontSize=size, leading=size + 2, textColor=color,
    ))


def table(headers, rows, widths, height):
    data = [[label(h, 8, white, True) for h in headers], *rows]
    result = Table(data, colWidths=widths, repeatRows=1, splitInRow=1,
                   minRowHeights=[29] + [height] * len(rows))
    result.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, HexColor("#F2F7FA")]),
        ("GRID", (0, 1), (-1, -1), .45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("TEXTCOLOR", (0, 1), (0, -1), INK),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return result


def check_row(check, titles):
    scope = []
    for key in check.items:
        link = f'<link href="https://pagopa.atlassian.net/browse/{key}"><b>{key}</b></link>'
        title = escape(titles.get(key) or "Titolo non disponibile")
        scope.append(label(f'<font color="#005FAC">{link}</font>  {title}', 9))
    scope.append(label(escape(check.strategy), 8, TEAL, True))
    return ["[  ]", scope, "", "", "", ""]


def render(product, version, gates, output, titles):
    title = f"{product} {version}  /  QA Checklist"
    doc = BaseDocTemplate(str(output), pagesize=A4, title=title,
                            leftMargin=MARGIN - 6, rightMargin=MARGIN - 6,
                            topMargin=103, bottomMargin=43)
    story = []
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)

    def decorate(canvas, document):
        index = int(document.pageTemplate.id)
        gate = gates[index - 1]
        when = gate.validation_start.strftime("%d/%m/%Y") if gate.validation_start else "da definire"
        canvas.setFillColor(TEAL)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(MARGIN, 804, "GO / NO-GO    •    ANTEPRIMA LOCALE")
        canvas.drawRightString(MARGIN + WIDTH, 804, f"QUALITY GATE   {index} / {len(gates)}")
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 19)
        canvas.drawString(MARGIN, 777, title)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(MARGIN, 753, f"Ambiente di validazione  /   {gate.environment.upper()}")
        canvas.setFont("Helvetica", 10)
        canvas.drawRightString(MARGIN + WIDTH, 753,
                               f"Inizio sessione di validazione  {when}     /     {len(gate.checks)} verifiche")
        canvas.setStrokeColor(LINE)
        canvas.line(MARGIN, 39, MARGIN + WIDTH, 39)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGIN, 24, "La QA Lead comunica il Ready To Prod dopo la compilazione della checklist.")
        canvas.drawRightString(MARGIN + WIDTH, 24, f"Pagina {document.page}")

    for index, gate in enumerate(gates, 1):
        doc.addPageTemplates(PageTemplate(id=str(index), frames=[frame], onPage=decorate))
        if index > 1:
            story.extend([NextPageTemplate(str(index)), PageBreak()])
        story.extend([
            label("Per ogni verifica completata indica l’autore e il link Jira all’evidenza. "
                  "Se la verifica non viene ripetuta, indica il motivo nella colonna Evidenze e note."),
            Spacer(1, 10),
            table(["Stato", "Work item e strategia<br/>(non modificare)", "Autore del<br/>check",
                   "Suite<br/>aggiuntive", "Tipo di<br/>configurazione", "Link tracciabilità<br/>Evidenze e note"],
                  [check_row(check, titles) for check in gate.checks],
                  [35, 206, 56, 58, 72, WIDTH - 427], 31),
        ])
    story.append(KeepTogether([
        Spacer(1, 14), label("Note per il rilascio e approvazioni aggiuntive", 11, TEAL, True),
        Spacer(1, 7), table(["ID", "Dettaglio nota", "Feedback del Servizio"],
                            [["", "", ""]] * 2, [74, 240, WIDTH - 314], 25),
    ]))
    doc.build(story)
