from __future__ import annotations

from app.collectors.base import BaseCollector
from app.core.utils import compact_whitespace, normalize_text


class RemotarCollector(BaseCollector):
    source_name = "remotar"

    def collect_jobs(self) -> list:
        html = self.http_client.get("https://remotar.com.br/").text
        soup = self.soup(html)
        jobs = []
        normalized_terms = [normalize_text(term) for term in self.search_terms if normalize_text(term)]
        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "")
            if "/vaga/" not in href:
                continue
            title = compact_whitespace(anchor.get_text(" ", strip=True))
            if not title:
                continue
            normalized_title = normalize_text(title)
            if normalized_terms and not any(term in normalized_title for term in normalized_terms):
                continue
            jobs.append(
                self.build_job(
                    title=title,
                    company_name="Remotar",
                    detail_url=href if href.startswith("http") else f"https://remotar.com.br{href}",
                    work_model="Remoto",
                    remote_br=True,
                    brazil_context=True,
                    language_context="pt-BR",
                    external_id=href.rstrip("/").split("/")[-1],
                )
            )
            if len(jobs) >= self.app_config.app.max_results_per_source:
                break
        return jobs
