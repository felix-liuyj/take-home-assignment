from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import pytest

from libs.report.generator import ReportGenerator

DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


@pytest.mark.asyncio()
async def test_report_generation_smoke(tmp_path) -> None:
    output_dir = tmp_path / "outputs"
    result = await ReportGenerator().generate(
        job_id="smoke",
        template_path=DOCS_DIR / "停车明细分析报告_模板.docx",
        data_path=DOCS_DIR / "data.csv",
        output_dir=output_dir,
        instructions=None,
    )

    assert result.output_path.exists()
    assert result.metrics["totalTransactions"] == 3674
    with ZipFile(result.output_path) as docx_file:
        names = set(docx_file.namelist())
        document_xml = docx_file.read("word/document.xml").decode("utf-8")
        footer_xml = docx_file.read("word/footer1.xml").decode("utf-8")
        settings_xml = docx_file.read("word/settings.xml").decode("utf-8")
    assert "停车明细分析报告" in document_xml
    assert "word/media/image1.png" in names
    assert "PAGE" in footer_xml
    assert "w:dirty=\"true\"" in footer_xml
    assert "<w:t>1</w:t>" not in footer_xml
    assert "w:updateFields" in settings_xml
