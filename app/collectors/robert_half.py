"""Modulo app/collectors/robert_half.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.utils import compact_whitespace, extract_emails, parse_datetime
from app.domain.enums import ContactStatus


class RobertHalfCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte RobertHalfCollector."""
    source_name = "roberthalf"

    def collect_jobs(self) -> list:
        """coleta dados externos e normaliza o resultado para o sistema."""
        jobs = []
        seen_urls: set[str] = set()
        for keyword in self.search_terms:
            html = self.http_client.get("https://www.roberthalf.com/br/pt/vagas", params={"keywords": keyword}).text
            soup = self.soup(html)
            for card in soup.select("rhcl-job-card"):
                headline = card.select_one("a[slot='headline']")
                if not headline:
                    continue
                title = compact_whitespace(headline.get_text(" ", strip=True))
                detail_url = headline.get("href")
                if not detail_url or detail_url in seen_urls:
                    continue
                seen_urls.add(detail_url)
                location = compact_whitespace((card.select_one("[data-subslot='location']") or card).get_text(" ", strip=True))
                worksite = compact_whitespace((card.select_one("[data-subslot='worksite']") or card).get_text(" ", strip=True))
                employment = compact_whitespace((card.select_one("[data-subslot='type']") or card).get_text(" ", strip=True))
                summary = compact_whitespace((card.select_one("[data-subslot='copy']") or card).get_text(" ", strip=True))
                published_raw = compact_whitespace((card.select_one("[data-subslot='date']") or card).get_text(" ", strip=True))
                jobs.append(
                    self.build_job(
                        title=title,
                        company_name="Robert Half",
                        detail_url=detail_url,
                        published_at=parse_datetime(published_raw, self.timezone),
                        employment_type=employment,
                        work_model=worksite.title() if worksite else None,
                        location_text=location,
                        remote_br=worksite.lower() == "remote",
                        brazil_context=True,
                        language_context="pt-BR",
                        external_id=card.get("job-id"),
                        description_summary=summary,
                        raw_metadata={"worksite": worksite, "keyword": keyword},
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
        job.description_text = compact_whitespace((soup.select_one("main") or soup).get_text(" ", strip=True))
        job.description_summary = job.description_text[:320] if job.description_text else job.description_summary
        emails = extract_emails(html)
        if emails:
            job.public_email = emails[0]
            job.company_domain = emails[0].split("@", maxsplit=1)[-1]
            job.contact_status = ContactStatus.CONFIRMADO
            job.recruiter_reference = emails[0]
        return job
