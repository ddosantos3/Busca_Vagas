"""Modulo app/collectors/linkedin.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from app.collectors.base import BaseCollector
from app.core.utils import compact_whitespace, extract_emails, parse_datetime, parse_relative_datetime
from app.domain.enums import ContactStatus


class LinkedInCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte LinkedInCollector."""
    source_name = "linkedin"

    def collect_jobs(self) -> list:
        """coleta dados externos e normaliza o resultado para o sistema."""
        jobs = []
        seen_urls: set[str] = set()
        for keyword in self.search_terms:
            url = f"https://www.linkedin.com/jobs/search/?{urlencode({'keywords': keyword, 'location': 'Brasil', 'f_WT': '2'})}"
            html = self.http_client.get(url).text
            soup = self.soup(html)
            for card in soup.select("ul.jobs-search__results-list li div.base-search-card"):
                link_node = card.select_one("a.base-card__full-link")
                title_node = card.select_one("h3.base-search-card__title")
                company_node = card.select_one("h4.base-search-card__subtitle a, h4.base-search-card__subtitle")
                location_node = card.select_one(".job-search-card__location")
                time_node = card.select_one("time")
                if not link_node or not title_node or not company_node:
                    continue
                detail_url = link_node.get("href")
                if not detail_url or detail_url in seen_urls:
                    continue
                seen_urls.add(detail_url)
                published_at = parse_datetime(time_node.get("datetime"), self.timezone) if time_node else parse_relative_datetime(
                    time_node.get_text(" ", strip=True) if time_node else "",
                    self.timezone,
                )
                location = compact_whitespace(location_node.get_text(" ", strip=True) if location_node else "Remoto")
                remote_br = "brazil" in location.lower() or "brasil" in location.lower()
                external_id = ""
                for attr in [card.get("data-entity-urn"), link_node.get("href")]:
                    if attr and "jobPosting:" in attr:
                        external_id = attr.rsplit("jobPosting:", maxsplit=1)[-1]
                jobs.append(
                    self.build_job(
                        title=compact_whitespace(title_node.get_text(" ", strip=True)),
                        company_name=compact_whitespace(company_node.get_text(" ", strip=True)),
                        detail_url=detail_url,
                        published_at=published_at,
                        work_model="Remoto",
                        location_text=location,
                        remote_br=remote_br,
                        brazil_context=remote_br,
                        external_id=external_id or None,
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
        description = compact_whitespace(
            (soup.select_one("div.description__text") or soup.select_one("div.show-more-less-html__markup")).get_text(" ", strip=True)
            if soup.select_one("div.description__text") or soup.select_one("div.show-more-less-html__markup")
            else ""
        )
        company = soup.select_one("a.topcard__org-name-link")
        location = soup.select_one("span.topcard__flavor--bullet")
        posted = soup.select_one("span.posted-time-ago__text")
        applicants = soup.select_one("figcaption.num-applicants__caption")
        job.company_name = compact_whitespace(company.get_text(" ", strip=True)) if company else job.company_name
        job.location_text = compact_whitespace(location.get_text(" ", strip=True)) if location else job.location_text
        job.published_at = parse_relative_datetime(posted.get_text(" ", strip=True), self.timezone) if posted else job.published_at
        job.description_text = description or job.description_text
        job.description_summary = compact_whitespace(description)[:320] if description else job.description_summary
        if applicants:
            text = compact_whitespace(applicants.get_text(" ", strip=True))
            job.competition_signal = text
        remote_br = any(term in compact_whitespace(f"{job.location_text} {description}").lower() for term in ["brasil", "brazil"])
        job.remote_br = remote_br
        job.brazil_context = remote_br or any(term in description.lower() for term in ["vaga", "requisitos", "portugu", "clt"])
        emails = extract_emails(html)
        if emails:
            job.public_email = emails[0]
            job.company_domain = emails[0].split("@", maxsplit=1)[-1]
            job.contact_status = ContactStatus.CONFIRMADO
        recruiter = soup.find(string=re.compile("applicant", re.I))
        if recruiter:
            job.recruiter_reference = compact_whitespace(str(recruiter))
        return job
