from __future__ import annotations

import asyncio
import shutil
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from libs.report.generator import ReportGenerator


async def main() -> None:
    root = Path(__file__).resolve().parents[2]
    output_dir = root / "sample_reports" / "generated"
    result = await ReportGenerator().generate(
        job_id="sample",
        template_path=root / "docs" / "停车明细分析报告_模板.docx",
        data_path=root / "docs" / "data.csv",
        output_dir=output_dir,
        instructions="重点关注收入抵扣、渠道结构和长时停车异常。",
    )
    final_path = root / "sample_reports" / "停车明细分析报告_样例.docx"
    final_path.parent.mkdir(parents=True, exist_ok=True)
    final_path.write_bytes(result.output_path.read_bytes())
    shutil.rmtree(output_dir, ignore_errors=True)
    print(final_path)


if __name__ == "__main__":
    asyncio.run(main())
