<div align="center">
  <img src="https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/server.svg" width="60" alt="Nexus Backend Logo"/>
  <h1 align="center">Nexus AI • Intelligence Engine</h1>
  <p align="center">
    <strong>High-Performance AI Orchestration Backend</strong>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
    <img src="https://img.shields.io/badge/Redis-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis" />
  </p>
</div>

<br/>

<div align="center">
  <img src="https://images.unsplash.com/photo-1558494949-ef010cbdcc31?q=80&w=2668&auto=format&fit=crop" width="100%" style="border-radius: 12px; margin-bottom: 20px;" alt="Abstract Server Tech"/>
</div>

## ⚙️ The Engine

The **Nexus AI Backend** is the high-throughput, async-first engine powering the Enterprise Workspace. Built on FastAPI, it handles multi-agent orchestration, RAG embeddings via pgvector, and distributed task queues with Celery.

---

## ⚡ Architecture Highlights

<details>
<summary><b>1. Multi-Agent Orchestration</b></summary>
<br/>
Handles dynamic routing between specialized agents (Data Analyst, Research, Writer, Coder) based on user query intent, maintaining isolated conversational state.
</details>

<details>
<summary><b>2. Distributed Task Queues</b></summary>
<br/>
Heavy workloads like document parsing, OCR, and scheduled analytics reports are offloaded to Celery workers backed by Redis, ensuring the main API loop never blocks.
</details>

<details>
<summary><b>3. Vector Database (RAG)</b></summary>
<br/>
Utilizes PostgreSQL with `pgvector` for efficient similarity search across millions of embedded document chunks.
</details>

<details>
<summary><b>4. Real-time Streaming</b></summary>
<br/>
Server-Sent Events (SSE) stream LLM generation tokens and internal chain-of-thought logs directly to the client with sub-second latency.
</details>

## 🚀 Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/Vinisha-10/Nexas_ai_backend.git
   cd Nexas_ai_backend
   ```

2. **Set up virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install requirements**
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch the FastAPI server**
   ```bash
   uvicorn app.main:app --reload
   ```

---
<div align="center">
  <sub>Engineered for Scale.</sub>
</div>
