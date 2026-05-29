"""Modulo app/collectors/michael_page.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from app.collectors.base import BaseCollector
from app.core.utils import compact_whitespace, extract_emails, normalize_text, parse_datetime
from app.domain.enums import ContactStatus


class MichaelPageCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte MichaelPageCollector."""
    source_name = "michaelpage"

    def collect_jobs(self) -> list:
        """coleta dados externos e normaliza o resultado para o sistema."""
        jobs = []
        seen_urls: set[str] = set()
        for keyword in self.search_terms:
            url = f"https://www.michaelpage.com.br/jobs?{urlencode({'search': keyword})}"
            html = self.http_client.get(url).text
            soup = self.soup(html)
            for row in soup.select("li.views-row"):
                anchor = row.select_one(".job-title a")
                if not anchor:
                    continue
                detail_url = f"https://www.michaelpage.com.br{anchor.get('href')}"
                if detail_url in seen_urls:
                    continue
                seen_urls.add(detail_url)
                title = compact_whitespace(anchor.get_text(" ", strip=True))
                location = compact_whitespace((row.select_one(".job-location") or row).get_text(" ", strip=True))
                employment = compact_whitespace((row.select_one(".job-contract-type") or row).get_text(" ", strip=True))
                summary = compact_whitespace((row.select_one(".job-summary") or row).get_text(" ", strip=True))
                jobs.append(
                    self.build_job(
                        title=title,
                        company_name="Michael Page",
                        detail_url=detail_url,
                        published_at=None,
                        employment_type=employment,
                        work_model="Nao informado",
                        location_text=location.replace(" ", " ", 1),
                        remote_br="remote" in summary.lower() or "remoto" in summary.lower(),
                        brazil_context=True,
                        language_context="pt-BR",
                        external_id=detail_url.rstrip("/").split("/")[-1],
                        description_summary=summary,
                        raw_metadata={"keyword": keyword},
                    )
                )
                if len(jobs) >= self.app_config.app.max_results_per_source:
                    return jobs
        return jobs

    def enrich(self, job):
        """Executa a rotina enrich deste modulo."""
        html = self.http_client.get(job.detail_url).text
        soup = self.soup(html)
        title = soup.select_one("h1")
        if title:
            job.title = compact_whitespace(title.get_text(" ", strip=True))
            job.normalized_title = normalize_text(title.get_text(" ", strip=True))
        body = soup.select_one(".job-description, .field--name-body") or soup.select_one("main")
        text = compact_whitespace(body.get_text(" ", strip=True)) if body else job.description_summary or ""
        job.description_text = text
        job.description_summary = text[:320] if text else job.description_summary
        date_match = re.search(r'datePosted"\s*:\s*"([^"]+)"', html, re.I) or re.search(r'Posted"\s*:\s*"([^"]+)"', html, re.I)
        if date_match:
            job.published_at = parse_datetime(date_match.group(1), self.timezone)
        job.remote_br = job.remote_br or any(term in text.lower() for term in ["remoto", "remote", "hybrid", "híbrido"])
        emails = extract_emails(html)
        if emails:
            job.public_email = emails[0]
            job.company_domain = emails[0].split("@", maxsplit=1)[-1]
            job.contact_status = ContactStatus.CONFIRMADO
        return job
