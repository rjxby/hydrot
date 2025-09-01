from io import BytesIO
import json
from bs4 import BeautifulSoup
import markdown
import spacy
from backend.models.content_types.content_type import ContentType
from backend.models.job import Job, JobStep
from backend.providers.queue.base_queue_provider import BaseQueueProvider
from backend.providers.storage.base_storage_provider import BaseStorageProvider
from backend.services.job_service import JobService
from backend.workers.base_job_worker import BaseJobWorker

nlp = spacy.load("en_core_web_sm")

class ExtractionWorker(BaseJobWorker):
    def __init__(self, service: JobService, input_queue: BaseQueueProvider, output_queue: BaseQueueProvider, storage_provider: BaseStorageProvider):
        super().__init__(self.__class__.__name__, service, input_queue, output_queue)
        self.storage_provider = storage_provider

    def _handle_job(self, job: Job) -> None:
        self.service.start_step(job, JobStep.EXTRACTION)
        self.logger.info(f"Extracting from {job.source_container} for job {job.id}")

        try:
            self._run_extraction(job)
            self.service.complete_step(job, JobStep.EXTRACTION)
            self.output_queue.send_message(job.to_json())
        except Exception as e:
            self.logger.exception(f"Extraction failed for job {job.id}: {e}")
            self.service.fail_job(job, str(e))

    def _run_extraction(self, job: Job) -> None:
        """Extraction with headers + text + code + images."""
        blob_names = self.storage_provider.list_files(job.source_container)

        if not blob_names:
            self.logger.warning(f"No blobs found in {job.source_container} for job {job.id}")
            return

        self.storage_provider.create_container_if_not_exists(job.extracted_data_container_name)

        for blob_name in blob_names:
            try:
                self._process_blob(job, blob_name)
            except Exception as e:
                self.logger.exception(f"Failed processing blob {blob_name} for job {job.id}: {e}")

    def _process_blob(self, job: Job, blob_name: str) -> None:
        """Process a single blob."""
        bio_origin = self.storage_provider.download(job.source_container, blob_name)
        md_text = bio_origin.read().decode("utf-8")
        sections = self._parse_markdown(md_text)

        processed = {
            "source": job.source_container,
            "sections": sections,
            "metadata": {"job_id": job.id},
        }

        bio_target = BytesIO(json.dumps(processed, indent=2).encode("utf-8"))
        self.storage_provider.upload(job.extracted_data_container_name, f"{blob_name}.json", bio_target)

    def _parse_markdown(self, md_text: str) -> list[dict]:
        """
        Robust markdown -> structured sections.
        Avoids spurious empty sections by creating sections only when needed.
        """
        html = markdown.markdown(md_text, extensions=["fenced_code", "tables", "attr_list", "md_in_html"])
        soup = BeautifulSoup(html, "html.parser")

        sections = []
        current_section = None  # start with None; only create when header/content found

        def flush_section():
            nonlocal current_section
            if not current_section:
                return
            if current_section.get("paragraphs"):
                sections.append(current_section)
            current_section = None

        def ensure_section(header=None):
            nonlocal current_section
            if current_section is None:
                current_section = {"header": header or "Untitled", "paragraphs": []}
            elif header is not None:
                current_section["header"] = header

        def text_sentences(text: str):
            text = text.strip()
            if not text:
                return []
            doc = nlp(text)
            return [s.text.strip() for s in doc.sents if s.text.strip()]

        def extract_images(el):
            imgs = []
            for img in el.find_all("img"):
                imgs.append({"type": ContentType.IMAGE.value, "alt": img.get("alt", ""), "src": img.get("src")})
            return imgs

        def extract_links_text(el):
            for a in el.find_all("a"):
                href = a.get("href", "")
                replacement = f"{a.get_text(strip=True)} ({href})" if href else a.get_text(strip=True)
                a.replace_with(replacement)
            return el.get_text().strip()

        def extract_table(el):
            rows = []
            for tr in el.find_all("tr"):
                cells = [td.get_text(strip=True) for td in tr.find_all(["th", "td"])]
                if cells:
                    rows.append(cells)
            return {"type": ContentType.TABLE.value, "rows": rows}

        def process_node(node):
            nonlocal current_section

            if isinstance(node, str):
                return

            name = node.name

            # Header -> finalize the previous non-empty section, start a new section
            if name and name.startswith("h") and len(name) == 2 and name[1].isdigit():
                # flush previous only if it had content
                flush_section()
                # create new section (but do not append until it has paragraphs)
                ensure_section(header=node.get_text(strip=True))
                return

            # paragraphs / div / blockquote
            if name in ("p", "div", "blockquote"):
                txt = extract_links_text(node)
                if txt:
                    ensure_section()  # ensure a section exists to attach this paragraph
                    sentences = text_sentences(txt)
                    current_section["paragraphs"].append({"type": ContentType.TEXT.value, "text": txt, "sentences": sentences})
                # images inside
                imgs = extract_images(node)
                for im in imgs:
                    ensure_section()
                    current_section["paragraphs"].append(im)
                return

            # lists
            if name in ("ul", "ol"):
                items = []
                for li in node.find_all("li", recursive=False):
                    li_text = extract_links_text(li)
                    items.append(li_text)
                if items:
                    ensure_section()
                    current_section["paragraphs"].append({"type": ContentType.LIST.value, "ordered": (name == "ol"), "items": items})
                # capture images inside the list
                imgs = extract_images(node)
                for im in imgs:
                    ensure_section()
                    current_section["paragraphs"].append(im)
                return

            # code blocks
            if name == "pre":
                code_text = ""
                lang = None
                code_tag = node.find("code")
                if code_tag:
                    code_text = code_tag.get_text()
                    classes = code_tag.get("class") or []
                    if classes:
                        lang = classes[0]
                        if lang.startswith("language-"):
                            lang = lang.split("language-")[-1]
                else:
                    code_text = node.get_text()
                ensure_section()
                current_section["paragraphs"].append({"type": ContentType.CODE.value, "language": lang, "text": code_text.strip()})
                return

            # tables
            if name == "table":
                t = extract_table(node)
                if t["rows"]:
                    ensure_section()
                    current_section["paragraphs"].append(t)
                imgs = extract_images(node)
                for im in imgs:
                    ensure_section()
                    current_section["paragraphs"].append(im)
                return

            # top-level image
            if name == "img":
                imgs = extract_images(node)
                for im in imgs:
                    ensure_section()
                    current_section["paragraphs"].append(im)
                return

            # hr -> treat as boundary, flush only if previous had content
            if name == "hr":
                flush_section()
                return

            # recurse
            for child in node.children:
                if getattr(child, "name", None) is None and not str(child).strip():
                    continue
                process_node(child)

        for top in list(soup.children):
            if getattr(top, "name", None) is None and not str(top).strip():
                continue
            process_node(top)

        # final flush: only append if there is content
        flush_section()
        return sections