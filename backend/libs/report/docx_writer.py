from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

from libs.report.formatting import money_text, percent_text
from libs.report.types import ChartBundle, MetricBundle


def write_report_docx(
    template_path: Path,
    output_path: Path,
    metrics: MetricBundle,
    charts: ChartBundle,
    plan: dict[str, Any],
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    document = Document(str(template_path))
    _clear_document(document)
    _configure_styles(document)
    _ensure_page_number_footer(document)
    _enable_field_update_on_open(document)
    title = document.add_heading("停车明细分析报告", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph(f"数据周期：{metrics.period_start} 至 {metrics.period_end}")
    document.add_paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    _add_metrics_section(document, metrics)
    _add_payment_section(document, charts, plan)
    _add_duration_section(document, charts, plan)
    _add_observations_section(document, plan)
    _add_recommendations_section(document, plan)
    document.save(str(output_path))
    return output_path


def _clear_document(document: Document) -> None:
    body = document._element.body
    for child in list(body):
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)


def _configure_styles(document: Document) -> None:
    normal = document.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal.font.size = Pt(10.5)
    for style_name in ["Heading 1", "Heading 2"]:
        style = document.styles[style_name]
        style.font.name = "Microsoft YaHei"
        style.font.bold = True


def _ensure_page_number_footer(document: Document) -> None:
    for section in document.sections:
        footer = section.footer
        _clear_footer(footer)
        paragraph = footer.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run("第 ")
        _add_page_field(paragraph)
        paragraph.add_run(" 页")


def _clear_footer(footer: Any) -> None:
    for child in list(footer._element):
        footer._element.remove(child)


def _add_page_field(paragraph: Paragraph) -> None:
    _add_field_char(paragraph, "begin")
    run = paragraph.add_run()
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    run._r.append(instruction)
    _add_field_char(paragraph, "separate")
    _add_field_char(paragraph, "end")


def _add_field_char(paragraph: Paragraph, field_type: str) -> None:
    run = paragraph.add_run()
    field_char = OxmlElement("w:fldChar")
    field_char.set(qn("w:fldCharType"), field_type)
    if field_type == "begin":
        field_char.set(qn("w:dirty"), "true")
    run._r.append(field_char)


def _enable_field_update_on_open(document: Document) -> None:
    settings = document.settings._element
    update_fields = settings.find(qn("w:updateFields"))
    if update_fields is None:
        update_fields = OxmlElement("w:updateFields")
        settings.append(update_fields)
    update_fields.set(qn("w:val"), "true")


def _add_metrics_section(document: Document, metrics: MetricBundle) -> None:
    document.add_heading("一、关键指标（硬性数字）", level=1)
    table = document.add_table(rows=1, cols=2)
    try:
        table.style = "Table Grid"
    except KeyError:
        pass
    header_cells = table.rows[0].cells
    header_cells[0].text = "指标"
    header_cells[1].text = "填写值"
    rows = [
        ("1. 总交易笔数", f"{metrics.total_transactions} 笔"),
        ("2. 应收总金额（元）", f"¥{money_text(metrics.total_receivable)}"),
        ("3. 实收总金额（元）", f"¥{money_text(metrics.total_collected)}"),
        ("4. 实际抵扣总额（元）", f"¥{money_text(metrics.total_actual_deductions)}"),
        ("5. 实收率（%）", percent_text(metrics.collection_rate_percent)),
        ("6. 主要支付方式", f"{metrics.top_payment_method} ×{metrics.top_payment_method_count}"),
    ]
    for label, value in rows:
        cells = table.add_row().cells
        cells[0].text = label
        cells[1].text = value


def _add_payment_section(document: Document, charts: ChartBundle, plan: dict[str, Any]) -> None:
    document.add_heading("二、支付方式与渠道", level=1)
    document.add_paragraph(str(plan["paymentChannelNarrative"]))
    document.add_heading("（一）支付方式分布图", level=2)
    document.add_picture(str(charts.payment_method_chart), width=Inches(6.3))


def _add_duration_section(document: Document, charts: ChartBundle, plan: dict[str, Any]) -> None:
    document.add_heading("三、停车时长分析", level=1)
    document.add_paragraph(str(plan["durationNarrative"]))
    document.add_picture(str(charts.duration_chart), width=Inches(6.3))


def _add_observations_section(document: Document, plan: dict[str, Any]) -> None:
    document.add_heading("四、补充观察", level=1)
    for index, item in enumerate(plan["supplementaryObservations"], 1):
        document.add_paragraph(f"{index}. {item}")


def _add_recommendations_section(document: Document, plan: dict[str, Any]) -> None:
    document.add_heading("五、结论与建议", level=1)
    for index, item in enumerate(plan["recommendations"], 1):
        document.add_paragraph(f"{index}. {item}")
