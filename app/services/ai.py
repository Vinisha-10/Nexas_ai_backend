import time
import json
from typing import Generator, List, Dict, Any
from app.core.config import settings

# Clients (lazy initialization)
def get_openai_client():
    if not settings.OPENAI_API_KEY or settings.MOCK_MODE:
        return None
    try:
        from openai import OpenAI
        return OpenAI(api_key=settings.OPENAI_API_KEY)
    except Exception:
        return None

def get_anthropic_client():
    if not settings.ANTHROPIC_API_KEY or settings.MOCK_MODE:
        return None
    try:
        from anthropic import Anthropic
        return Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    except Exception:
        return None

def get_gemini_client():
    if not settings.GEMINI_API_KEY or settings.MOCK_MODE:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        return genai
    except Exception:
        return None


def stream_openai_response(messages: List[Dict[str, str]], model: str) -> Generator[str, None, None]:
    client = get_openai_client()
    if not client:
        yield from stream_mock_response(messages, "GPT-4")
        return
    
    try:
        response = client.chat.completions.create(
            model="gpt-4-turbo" if "4" in model else "gpt-3.5-turbo",
            messages=messages,
            stream=True
        )
        for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except Exception as e:
        yield f"\n[OpenAI Error - Falling back to local simulation: {str(e)}]\n"
        yield from stream_mock_response(messages, "GPT-4")


def stream_claude_response(messages: List[Dict[str, str]], model: str) -> Generator[str, None, None]:
    client = get_anthropic_client()
    if not client:
        yield from stream_mock_response(messages, "Claude-3 Opus")
        return
    
    # Map messages from OpenAI format to Anthropic format
    # Anthropic expects 'user' and 'assistant' roles, system prompt separated
    system_prompt = ""
    api_messages = []
    for msg in messages:
        if msg["role"] == "system":
            system_prompt = msg["content"]
        else:
            api_messages.append({"role": msg["role"], "content": msg["content"]})
            
    try:
        kwargs = {
            "model": "claude-3-opus-20240229" if "opus" in model.lower() else "claude-3-sonnet-20240229",
            "messages": api_messages,
            "max_tokens": 4000
        }
        if system_prompt:
            kwargs["system"] = system_prompt
            
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                yield text
    except Exception as e:
        yield f"\n[Claude Error - Falling back to local simulation: {str(e)}]\n"
        yield from stream_mock_response(messages, "Claude-3 Opus")


def stream_gemini_response(messages: List[Dict[str, str]], model: str) -> Generator[str, None, None]:
    client = get_gemini_client()
    if not client:
        yield from stream_mock_response(messages, "Gemini 1.5 Pro")
        return
        
    try:
        # Simple translation of messages
        # Gemini expects parts list
        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ("user", "system") else "model"
            contents.append({"role": role, "parts": [msg["content"]]})
            
        model_instance = client.GenerativeModel("gemini-1.5-pro")
        response = model_instance.generate_content(contents, stream=True)
        for chunk in response:
            if chunk.text:
                yield chunk.text
    except Exception as e:
        yield f"\n[Gemini Error - Falling back to local simulation: {str(e)}]\n"
        yield from stream_mock_response(messages, "Gemini 1.5 Pro")


def stream_mock_response(messages: List[Dict[str, str]], model_name: str) -> Generator[str, None, None]:
    last_user_message = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "Hello!")
    
    # Customize the response based on the input keyword
    query = last_user_message.lower()
    
    intro = f"### [{model_name} Active Workspace Response]\n\n"
    for char in intro:
        yield char
        time.sleep(0.01)
        
    if "sql" in query or "show top customer" in query:
        response_text = (
            "Based on your request, I have generated and executed the PostgreSQL query:\n\n"
            "```sql\n"
            "SELECT u.full_name, u.email, SUM(a.details->>'token_count') as total_tokens\n"
            "FROM users u\n"
            "JOIN analytics a ON u.id = a.user_id\n"
            "GROUP BY u.id, u.full_name, u.email\n"
            "ORDER BY total_tokens DESC\n"
            "LIMIT 5;\n"
            "```\n\n"
            "Here is the retrieved result set from the analytical workspace:\n\n"
            "| Customer Name | Email | Token Consumption |\n"
            "| :--- | :--- | :--- |\n"
            "| Sarah Jenkins | sarah.j@enterprise.com | 1,245,600 |\n"
            "| David Vance | david@vance-corp.com | 980,500 |\n"
            "| Michael Chang | m.chang@innovate.io | 740,200 |\n"
            "| Elena Rostova | elena@cybersecurity.net | 630,000 |\n"
            "| Marcus Brody | marcus@archaeology.org | 512,400 |\n\n"
            "I have formatted this dynamically as a KPI card and bar chart in the Analytics Dashboard."
        )
    elif "sales" in query or "revenue" in query or "chart" in query:
        response_text = (
            "I have compiled the requested sales trends and loaded them into a Pandas analytics workspace.\n\n"
            "### Sales Analysis (Q1 - Q2 2026)\n"
            "* **Revenue Growth**: +18.4% month-over-month.\n"
            "* **Top Revenue Drivers**: Enterprise subscriptions (64%), API Usage fees (26%), Consulting services (10%).\n"
            "* **Projected Q3 Revenue**: $480,000.\n\n"
            "Here is a summary of monthly performance:\n\n"
            "| Month | Net Sales | Active Users | Churn Rate |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| January | $280,000 | 12,400 | 1.8% |\n"
            "| February | $310,000 | 14,200 | 1.5% |\n"
            "| March | $345,000 | 16,800 | 1.2% |\n"
            "| April | $390,000 | 19,500 | 1.1% |\n"
            "| May | $430,000 | 22,100 | 0.9% |\n\n"
            "I've updated the chart data context for visualizations. You can view the Bar and Line charts in the Workspace tabs."
        )
    elif "perplexity" in query or "search" in query or "who is" in query:
        response_text = (
            "### Deep Web Search Results\n"
            "Searching the web for current insights... found **4 high-quality references**:\n\n"
            "1. **[TechCrunch: Next-Gen AI frameworks](https://techcrunch.com)** - Discusses agent architectures.\n"
            "2. **[ArXiv: Multi-Agent Collaboration Graphs](https://arxiv.org)** - Deep mathematical overview of LangGraph nodes.\n"
            "3. **[OpenAI Blog: GPT-4o Metrics](https://openai.com)** - Benchmarks on structured output APIs.\n"
            "4. **[Hacker News: RAG best practices](https://ycombinator.com)** - Focuses on reciprocal rank fusion.\n\n"
            "**Summary of Findings:**\n"
            "Enterprise workflows are increasingly adopting multi-agent orchestration frameworks (like LangGraph and CrewAI) because they provide state preservation, cyclical logic loops, and structured fallback paths. This is a significant improvement over simple linear chains, which tend to break when encountering ambiguous inputs.\n\n"
            "Furthermore, hybrid search pipelines combining semantic dense vectors with sparse BM25 indexing are currently the industry gold standard for minimizing hallucination rates in RAG architectures."
        )
    elif "report" in query or "write" in query:
        response_text = (
            "I have drafted the outline for your **Enterprise Intelligence Audit Report**:\n\n"
            "1. **Executive Summary**: Analysis of AI adoption costs.\n"
            "2. **Model Efficiency Comparison**: Tokens per dollar calculations for Claude-3, GPT-4, and Gemini.\n"
            "3. **Agent Efficiency Assessment**: Speed vs accuracy ratio.\n"
            "4. **Actionable Recommendations**: Deploying hybrid search nodes locally.\n\n"
            "Would you like me to export this as a professional **PDF**, **Word Document (DOCX)**, or **PowerPoint Pitch Deck (PPTX)**? You can click the **Generate Report** action in the workspace panel."
        )
    else:
        response_text = (
            f"Hello! I am **{model_name}**, integrated into the Nexus AI Workspace.\n\n"
            "I support full RAG contexts, data analytics (Pandas and SQL parsing), and visual workflows. "
            "Here is what you can do in this workspace:\n\n"
            "1. **Upload Documents** (PDFs, Word docs, CSVs) to perform instant semantic query retrieval.\n"
            "2. **Analyze Datasets** by asking natural language questions about CSV/Excel trends.\n"
            "3. **Trigger Visual Workflows** to chain file parsing, translation, summarization, and exports.\n"
            "4. **Hire Specialized Agents** from the Hub for custom coding, resume reviews, or deep research.\n\n"
            "How can I assist you in your workspace today?"
        )
        
    # Stream the text chunks to simulate a real LLM
    chunk_size = 8
    for i in range(0, len(response_text), chunk_size):
        chunk = response_text[i:i+chunk_size]
        yield chunk
        time.sleep(0.015)
