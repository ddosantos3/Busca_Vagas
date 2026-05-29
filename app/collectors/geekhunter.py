"""Modulo app/collectors/geekhunter.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import re
from urllib.parse import urlencode

from app.collectors.base import BaseCollector
from app.core.utils import compact_whitespace, extract_emails, parse_relative_datetime
from app.domain.enums import ContactStatus


class GeekHunterCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte GeekHunterCollector."""
    source_name = "geekhunter"

    def collect_jobs(self) -> list:
        """coleta dados externos e normaliza o resultado para o sistema."""
        jobs = []
        seen_urls: set[str] = set()
        for keyword in self.search_terms:
            url = f"https://www.geekhunter.com.br/vagas?{urlencode({'query': keyword})}"
            html = self.http_client.get(url).text
            soup = self.soup(html)
            for anchor in soup.find_all("a", href=True, attrs={"aria-label": "Visualizar vaga"}):
                detail_url = anchor["href"]
                if detail_url in seen_urls:
                    continue
                seen_urls.add(detail_url)
                title_node = anchor.select_one("p.chakra-text.css-q4uo1b")
                time_node = anchor.find(string=re.compile("Publicada há", re.I))
                content = compact_whitespace(anchor.get_text(" ", strip=True))
                if not title_node:
                    continue
                work_model = "Remoto" if "Remoto" in content else "Hibrido" if "Híbrido" in content or "Hibrido" in content else None
                location_match = re.search(r"([A-Za-zÀ-ÿ\s]+ - [A-Z]{2})", content)
                location = compact_whitespace(location_match.group(1)) if location_match else None
                published_at = parse_relative_datetime(str(time_node), self.timezone) if time_node else self.now
                jobs.append(
                    self.build_job(
                        title=compact_whitespace(title_node.get_text(" ", strip=True)),
                        company_name=detail_url.split("/")[3].replace("-", " ").title(),
                        detail_url=detail_url,
                        published_at=published_at,
                        work_model=work_model,
                        location_text=location,
                        remote_br=bool(work_model == "Remoto"),
                        brazil_context=True,
                        language_context="pt-BR",
                        external_id=detail_url.rstrip("/").split("/")[-1],
                        raw_metadata={"keyword": keyword, "preview": content},
                    )
                )
                if len(jobs) >= self.app_config.app.max_results_per_source:
                    return jobs
        return jobs

    def enrich(self, job):
        """Executa a rotina enrich deste modulo."""
        html = self.http_client.get(job.detail_url).text
        soup = self.soup(html)
        section = soup.select_one("main section") or soup.select_one("section")
        text = compact_whitespace(section.get_text(" ", strip=True)) if section else ""
        job.description_text = text or job.description_text
        job.description_summary = text[:320] if text else job.description_summary
        seniority_match = re.search(r"N[íi]vel de Experi[êe]ncia\s+([A-Za-zÀ-ÿ]+)", text, re.I)
        if seniority_match:
            job.seniority = compact_whitespace(seniority_match.group(1)).title()
        if "Remoto" in text:
            job.work_model = "Remoto"
        elif "Híbrido" in text or "Hibrido" in text:
            job.work_model = "Hibrido"
        emails = extract_emails(html)
        if emails:
            job.public_email = emails[0]
            job.company_domain = emails[0].split("@", maxsplit=1)[-1]
            job.contact_status = ContactStatus.CONFIRMADO
        return job
