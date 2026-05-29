"""Gera planilhas Excel com os resultados das execucoes de vagas."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from app.core.config import get_runtime_settings
from app.domain.models import JobRecord, PipelineRun


class ExcelExporter:
    """Representa ExcelExporter dentro da arquitetura do projeto."""
    def __init__(self) -> None:
        """Funcao interna que apoia exporter em init."""
        settings = get_runtime_settings()
        self.export_dir = Path(settings.export_dir)
        self.export_dir.mkdir(parents=True, exist_ok=True)

    def export(self, run: PipelineRun, jobs: list[JobRecord]) -> str:
        """Executa a rotina export deste modulo."""
        workbook = Workbook()
        jobs_sheet = workbook.active
        jobs_sheet.title = "vagas"
        headers = [
            "Empresa",
            "Cargo",
            "Nivel",
            "Tipo",
            "Data",
            "Link",
            "Email",
            "Score",
            "Status",
            "Fonte",
            "Localidade",
            "Remoto BR",
            "Hash",
            "Score detalhado",
            "Dominio",
            "Contato",
            "Observacoes",
        ]
        jobs_sheet.append(headers)
        header_fill = PatternFill(fill_type="solid", fgColor="102A43")
        header_font = Font(color="FFFFFF", bold=True)
        for cell in jobs_sheet[1]:
            cell.fill = header_fill
            cell.font = header_font

        for job in jobs:
            jobs_sheet.append(
                [
                    job.company_name,
                    job.title,
                    job.seniority,
                    job.employment_type,
                    job.published_at.isoformat() if job.published_at else "",
                    job.detail_url,
                    job.public_email,
                    job.score,
                    job.status.value,
                    job.source_label,
                    job.location_text,
                    "Sim" if job.remote_br else "Nao",
                    job.job_hash,
                    job.score_summary,
                    job.company_domain,
                    job.contact_status.value,
                    job.notes,
                ]
            )

        summary_sheet = workbook.create_sheet("execucao")
        summary_sheet.append(["Run ID", run.run_id])
        summary_sheet.append(["Trigger", run.trigger])
        summary_sheet.append(["Inicio", run.started_at.isoformat()])
        summary_sheet.append(["Fim", run.ended_at.isoformat() if run.ended_at else ""])
        summary_sheet.append(["Status", run.status.value])
        summary_sheet.append(["Exportadas", run.counts.exported_jobs])
        summary_sheet.append(["Validas", run.counts.valid_jobs])
        summary_sheet.append(["Descartadas", run.counts.discarded_jobs])

        export_path = self.export_dir / f"vagas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        workbook.save(export_path)
        return str(export_path.resolve())

