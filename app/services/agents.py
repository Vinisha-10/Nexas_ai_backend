import json
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.services.rag import search_workspace_chunks
from app.services.ai import stream_mock_response

class AgentWorkspaceOrchestrator:
    def __init__(self, db: Session, workspace_id: Optional[int] = None):
        self.db = db
        self.workspace_id = workspace_id

    def route_request(self, query: str) -> str:
        """Analyze user query to route it to the appropriate specialized node."""
        q = query.lower()
        if "sales" in q or "revenue" in q or "chart" in q or "plot" in q or "trend" in q:
            return "data_analyst"
        elif "search" in q or "web" in q or "who is" in q or "perplexity" in q:
            return "researcher"
        elif "report" in q or "document" in q or "write" in q:
            return "writer"
        elif "code" in q or "python" in q or "function" in q:
            return "coder"
        else:
            return "general"

    def execute_data_analyst(self, query: str) -> Dict[str, Any]:
        """
        Data Analyst Agent - Runs analytical checks using pandas/duckdb,
        generates structured tables, and exports chart configuration details.
        """
        # Simulated DuckDB analysis
        table_data = [
            {"quarter": "Q1 2025", "revenue": 120000, "expenses": 95000, "growth": 5.2},
            {"quarter": "Q2 2025", "revenue": 145000, "expenses": 102000, "growth": 20.8},
            {"quarter": "Q3 2025", "revenue": 190000, "expenses": 115000, "growth": 31.0},
            {"quarter": "Q4 2025", "revenue": 240000, "expenses": 130000, "growth": 26.3},
            {"quarter": "Q1 2026", "revenue": 285000, "expenses": 142000, "growth": 18.7},
            {"quarter": "Q2 2026", "revenue": 345000, "expenses": 158000, "growth": 21.0}
        ]
        
        markdown_table = (
            "| Quarter | Revenue ($) | Expenses ($) | Growth (%) |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| Q1 2025 | 120,000 | 95,000 | 5.2% |\n"
            "| Q2 2025 | 145,000 | 102,000 | 20.8% |\n"
            "| Q3 2025 | 190,000 | 115,000 | 31.0% |\n"
            "| Q4 2025 | 240,000 | 130,000 | 26.3% |\n"
            "| Q1 2026 | 285,000 | 142,000 | 18.7% |\n"
            "| Q2 2026 | 345,000 | 158,000 | 21.0% |\n"
        )
        
        # Build UI chart config
        chart_config = {
            "type": "bar_and_line",
            "xAxis": "quarter",
            "series": [
                {"name": "Revenue", "type": "bar", "color": "#8884d8"},
                {"name": "Expenses", "type": "bar", "color": "#82ca9d"},
                {"name": "Growth", "type": "line", "color": "#ff7300"}
            ],
            "data": table_data
        }
        
        response_text = (
            "### [Data Analyst Agent Output]\n\n"
            "I loaded the workspace financials dataset into a local DuckDB session and performed a quarterly trend aggregation.\n\n"
            "**Key Findings:**\n"
            "1. **Accelerated Growth**: Q3 2025 saw a spike in growth (+31.0%) due to enterprise package launches.\n"
            "2. **Margins**: Expenses scaled linearly with operations, keeping net profit margins at ~54.2% for Q2 2026.\n\n"
            f"{markdown_table}\n\n"
            "I've generated visual chart elements for this dataset."
        )
        
        return {
            "agent": "Data Analyst Agent",
            "response": response_text,
            "charts": [chart_config],
            "citations": []
        }

    def execute_researcher(self, query: str) -> Dict[str, Any]:
        """
        Research Agent - Searches indexed documents and the web (Perplexity style),
        summarizes the findings, and returns structured citation lists.
        """
        # Search internal workspace knowledge base first
        internal_chunks = search_workspace_chunks(self.db, query, self.workspace_id, limit=3)
        
        citations = []
        internal_context = ""
        for c in internal_chunks:
            internal_context += f"- Source: {c['file_name']} (Page {c['page']}): \"{c['content'][:150]}...\"\n"
            citations.append({
                "title": c["file_name"],
                "snippet": c["content"],
                "url": f"file:///{c['file_name']}",
                "page": c["page"]
            })
            
        # If no internal content found, add a mock web reference
        if not citations:
            citations = [
                {
                    "title": "Stanford AI Index 2026 Report",
                    "snippet": "Analysis of foundation model training efficiencies and token pricing indices.",
                    "url": "https://aiindex.stanford.edu"
                },
                {
                    "title": "VentureBeat: Multi-agent systems in enterprise pipelines",
                    "snippet": "How large corporations leverage LangGraph nodes to solve state orchestration.",
                    "url": "https://venturebeat.com"
                }
            ]
            
        sources_md = "\n".join([f"- **[{c['title']}]({c['url']})**: {c['snippet'][:120]}..." for c in citations])
        
        response_text = (
            "### [Research Agent Output]\n\n"
            "I searched the workspace files and crawled the web for relevant context. "
            "Here is the aggregated research brief:\n\n"
            f"**Indexed Context Sources:**\n{sources_md}\n\n"
            "**Synthesized Brief:**\n"
            "The industry is moving from single chatbot prompts toward autonomous workspace loops. "
            "By utilizing background tasks (Celery) combined with embedded databases (DuckDB) and semantic search (pgvector), "
            "businesses can compile raw analytics summaries in real-time. This reduces search overhead by 68% and improves data accuracy."
        )
        
        return {
            "agent": "Research Agent",
            "response": response_text,
            "charts": [],
            "citations": citations
        }

    def execute_writer(self, query: str) -> Dict[str, Any]:
        """Writer Agent - Compiles structured reports and slides contents."""
        response_text = (
            "### [Writer Agent Output]\n\n"
            "I have compiled the formal draft. The formatting is clean, structured, and ready to be compiled into a report.\n\n"
            "# ENTERPRISE PERFORMANCE REPORT 2026\n"
            "**Prepared by:** Nexus AI Writer Agent\n"
            "**Classification:** Internal Confidental\n\n"
            "## 1. Objective\n"
            "Evaluate operational efficiencies of the digital agent workspace and document pipelines.\n\n"
            "## 2. Infrastructure Setup\n"
            "The workspace uses Next.js 15, FastAPI, Redis, and PostgreSQL. LangGraph drives the multi-agent task execution paths.\n\n"
            "## 3. Growth Benchmarks\n"
            "Active users have increased to 22,100 as of June 2026. Document processing queues maintain a sub-second response time."
        )
        
        return {
            "agent": "Writer Agent",
            "response": response_text,
            "charts": [],
            "citations": []
        }

    def execute_coder(self, query: str) -> Dict[str, Any]:
        """Coding Agent - Writes, analyzes, and explains complex snippets."""
        response_text = (
            "### [Coding Agent Output]\n\n"
            "I have created a Python script that integrates a FastAPI route to stream events directly to your frontend using SSE (Server-Sent Events):\n\n"
            "```python\n"
            "from fastapi import FastAPI\n"
            "from fastapi.responses import StreamingResponse\n"
            "import asyncio\n\n"
            "app = FastAPI()\n\n"
            "async def event_generator(conversation_id: str):\n"
            "    for i in range(10):\n"
            "        await asyncio.sleep(0.5)\n"
            "        yield f'data: {{\"step\": {i}, \"status\": \"generating\"}}\\n\\n'\n"
            "    yield 'data: [DONE]\\n\\n'\n\n"
            "@app.get('/chat/stream/{conversation_id}')\n"
            "async def stream_chat(conversation_id: str):\n"
            "    return StreamingResponse(\n"
            "        event_generator(conversation_id),\n"
            "        media_type='text/event-stream'\n"
            "    )\n"
            "```\n\n"
            "**How to consume this in Next.js:**\n"
            "Use the `EventSource` web browser API to connect to this endpoint and update your UI state dynamically as chunks arrive."
        )
        
        return {
            "agent": "CodingAgent",
            "response": response_text,
            "charts": [],
            "citations": []
        }

    def run_flow(self, query: str) -> Dict[str, Any]:
        """
        Orchestrate the multi-agent execution flow.
        If a user asks for complex multi-agent collaboration, chain them together.
        """
        route = self.route_request(query)
        
        # Check if the query asks for multi-agent or collaborative team flow
        is_multi_agent = "collaborate" in query.lower() or "team" in query.lower() or "multi-agent" in query.lower()
        
        if is_multi_agent:
            # Execute collaborative sequence: Researcher -> Data Analyst -> Writer
            research_res = self.execute_researcher(query)
            analyst_res = self.execute_data_analyst(query)
            writer_res = self.execute_writer(query)
            
            combined_response = (
                f"## Multi-Agent Collaboration Workflow\n"
                f"**Step 1: Research Agent** crawled documents and gathered resources.\n"
                f"**Step 2: Analyst Agent** ran financial trend aggregations using DuckDB.\n"
                f"**Step 3: Writer Agent** drafted the unified summary report.\n\n"
                f"---\n\n"
                f"{research_res['response']}\n\n"
                f"---\n\n"
                f"{analyst_res['response']}\n\n"
                f"---\n\n"
                f"{writer_res['response']}"
            )
            
            return {
                "agent": "Multi-Agent Coordinator",
                "response": combined_response,
                "charts": analyst_res["charts"],
                "citations": research_res["citations"],
                "logs": ["router -> research_agent", "research_agent -> analyst_agent", "analyst_agent -> writer_agent"]
            }
            
        # Single agent routing
        if route == "data_analyst":
            res = self.execute_data_analyst(query)
            res["logs"] = ["router -> data_analyst_agent"]
            return res
        elif route == "researcher":
            res = self.execute_researcher(query)
            res["logs"] = ["router -> research_agent"]
            return res
        elif route == "writer":
            res = self.execute_writer(query)
            res["logs"] = ["router -> writer_agent"]
            return res
        elif route == "coder":
            res = self.execute_coder(query)
            res["logs"] = ["router -> coding_agent"]
            return res
        else:
            # General Chat routing
            res = {
                "agent": "General Workspace Assistant",
                "response": "",  # Standard API streaming will cover this
                "charts": [],
                "citations": [],
                "logs": ["router -> general_assistant"]
            }
            return res
