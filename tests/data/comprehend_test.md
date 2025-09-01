<!--
metadata:
  title: "Comprehend Test Document"
  source: "azure-devops-wiki-sample"
  author: "TestUser"
  version: "v1.1"
  unique_doc_id: "CTD-2025-001"
  last_modified: "2025-08-20"
-->

# Project Onboarding — Comprehend Test Document

> This file is intentionally rich and noisy to test extraction, chunking, OCR, and image extraction.

## 1. Overview

Welcome! This document contains headings, subheadings, lists, code blocks, inline images, embedded base64 images, tables, multilingual text, and a very long paragraph to stress test chunking and token limits.

**Key points**
- Purpose: test ingestion pipeline (markdown parsing, attachments extraction, OCR, chunking).
- Source: Azure DevOps Wiki (simulated).
- Target blob prefix: `wiki/comprehend_test.md`

**Key values for testing:**
- Project Phoenix Code: **PX-9472**
- Unique Employee ID: **EMP-12345**
- Fake API Key (to test redaction): `API_KEY=TEST-12345-XYZ`
- Target blob prefix: `wiki/comprehend_test.md`

---

## 2. Quick Start Steps

1. Read the Overview.
2. Verify that images referenced under `assets/` are uploaded.
3. Submit job to backend using container `raw-wiki` and prefix `wiki/`.

---

## 3. Example Code (Python)

```python
# sample function to greet
def greet(name: str) -> str:
    return f"Hello, {name}!"

print(greet("Comprehend Tester"))
```

Inline code: `pip install -r requirements.txt`

---

## 4. Important Notes / TODOs

- TODO: redact secrets before production — ex: `API_KEY=REDACTED`.
- Confidential marker: **[CONFIDENTIAL]** — this is a test marker to verify detection.

---

## 5. Images & Attachments

Inline image (asset expected at `assets/team-logo.png`):

![Team Logo](assets/team-logo.png)

Remote image (external URL):

![Python Logo](https://www.python.org/static/community_logos/python-logo.png)

Embedded tiny base64 PNG (one-pixel red) — tests extracting embedded data URIs:

![inline-red-dot](data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAoMBgBfN1h8AAAAASUVORK5CYII=)

> Note: pipeline should save `assets/*` files to a private blob container and rewrite links or preserve metadata.

---

## 6. Sample Table

| Feature              | Present | Notes |
|---------------------:|:-------:|:------|
| Headings             |   ✓     | multiple levels |
| Code blocks          |   ✓     | python example |
| Images (external)    |   ✓     | preserved link |
| Images (assets)      |   ✓     | should be uploaded to assets/ |
| Embedded base64 image|   ✓     | test extraction |
| Long paragraphs      |   ✓     | chunking stress test |

---

## 7. Long text (repeated paragraph for chunking)

This paragraph is intentionally repeated multiple times to create a long block of text for chunking. It contains technical words, lists, and some repeated patterns to simulate large wiki pages.

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio. Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet. Duis sagittis ipsum. Praesent mauris.

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio. Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet. Duis sagittis ipsum. Praesent mauris.

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio. Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet. Duis sagittis ipsum. Praesent mauris.

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio. Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet. Duis sagittis ipsum. Praesent mauris.

Lorem ipsum dolor sit amet, consectetur adipiscing elit. Integer nec odio. Praesent libero. Sed cursus ante dapibus diam. Sed nisi. Nulla quis sem at nibh elementum imperdiet. Duis sagittis ipsum. Praesent mauris.

---

## 8. Multilingual sample

English: Hello world.
Español: ¡Hola mundo!
中文: 你好，世界！

---

## 9. Links and references

- Product spec: [Spec Doc](https://example.com/spec)
- Internal guide (should be local asset): `assets/internal-guide.pdf`  ← upload if you want to test PDF extraction

---

## 10. Endnotes / Attribution

Document created for pipeline testing. If your pipeline finds `CONFIDENTIAL` tokens, validate redaction rules.
