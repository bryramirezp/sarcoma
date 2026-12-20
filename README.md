> **Este repositorio está archivado.**
> Sarkome se redujo a un solo repositorio: **[bryramirezp/sarkome](https://github.com/bryramirezp/sarkome)**,
> que reúne el grafo, el agente y los documentos. El grafo está en vivo y se
> puede recorrer en [barp.me/sarkome/grafo](https://barp.me/sarkome/grafo/).
>
> *This repository is archived. Sarkome now lives in one place: [bryramirezp/sarkome](https://github.com/bryramirezp/sarkome).*

---

﻿# Sarcoma.dev

We are an Alveolar Soft Part Sarcoma research company. We are building the world's most important platform dedicated to advancing ASPS understanding, treatment, and patient impact.

---

## Roadmap

### Today (Dec 2025)  Research Robot (Backend)
**Physically:** Python code in the repo (scripts like main.py and stack.py).

**What it does:** Runs continuously, reads PubMed, filters noise, and stores useful findings. No public UI yet  just the engine.

### Jan 2026  Living Database (Data Asset)
**Physically:** An S3 bucket of JSON files plus a well-organized DynamoDB table.

**Value:** A clean, queryable dataset  e.g., answer "How many Phase 2 trials failed?" in milliseconds.

**Unique angle:** Auto-updates every 24 hours  a "living systematic review."

### Future (2027+)  Intelligence API (Product)
**Physically:** An API endpoint (and possibly a simple frontend).

**What it does:** Lets doctors, apps, and pharma query the system. Example: a rural doctor asks "Current treatments for pulmonary metastasis" and the system returns evidence-cited answers using RAG + a Vector DB.

---

## Features

- **Automated Paper Scraping:** Retrieves medical papers from PubMed API
- **LLM Analysis:** Uses LLM for intelligent content analysis and structuring
- **Vector Database Integration:** Stores embeddings in Pinecone for semantic search
- **Serverless Architecture:** Built on AWS Lambda, Step Functions, and CDK
- **Data Storage:** Raw PDFs/JSONs in S3, metadata in DynamoDB

## Architecture

- **Infrastructure as Code:** AWS CDK (Python) in sarcoma_stack.py
- **Compute:** AWS Lambda (BioScraperFunction) running Python 3.10
- **Orchestration:** AWS Step Functions (SarcomaOrchestrator)
- **Storage:**
  - S3 (SarcomaRawLake) for raw data
  - DynamoDB (SarcomaMetadata) for paper catalog
- **External Services:**
  - LLM via Openrouter
  - Pinecone Vector Database
  - PubMed API
