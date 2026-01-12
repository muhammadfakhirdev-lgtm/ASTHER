import sys
import os
import asyncio
import traceback
import sqlite3
from datetime import datetime
from pathlib import Path

# --- ENV LOAD ---
try:
    from dotenv import load_dotenv
    current_script_dir = Path(__file__).resolve().parent
    env_path = current_script_dir / ".env"
    if not env_path.exists():
        env_path = current_script_dir.parent / ".env"
    load_dotenv(dotenv_path=env_path, override=True)
except ImportError:
    pass

# --- IMPORTS ---
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, ToolMessage, AIMessage, SystemMessage
from langchain_core.tools import StructuredTool

# 1. GitHub
try:
    from github import Github
    GITHUB_AVAILABLE = True
except ImportError:
    GITHUB_AVAILABLE = False

# 2. Notion
try:
    from notion_client import Client as NotionClient
    NOTION_AVAILABLE = True
except ImportError:
    NOTION_AVAILABLE = False

# 3. Google Drive (ADC)
try:
    import google.auth
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

# 4. Slack
try:
    from slack_sdk import WebClient
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False

# 5. Charts (Matplotlib)
try:
    import matplotlib.pyplot as plt
    CHARTS_AVAILABLE = True
except ImportError:
    CHARTS_AVAILABLE = False

# 6. PDF Generation (ReportLab PLATYPUS Engine - The Pro Upgrade)
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

# 7. Financial Data (Yahoo Finance)
try:
    import yfinance as yf
    FINANCE_AVAILABLE = True
except ImportError:
    FINANCE_AVAILABLE = False

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(PROJECT_ROOT, "chat_history.db")

# --- DATABASE HELPERS ---
def init_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS history 
                     (id INTEGER PRIMARY KEY, role TEXT, content TEXT, timestamp TEXT)''')
        conn.commit()
        conn.close()
    except Exception: pass

def save_to_db(role, content):
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO history (role, content, timestamp) VALUES (?, ?, ?)", 
                  (role, str(content), datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception: pass

# --- REAL TOOLS IMPLEMENTATION ---

def check_github_issues(repo_name: str, limit: int = 1) -> str:
    """Fetches the latest open issues from a GitHub repository."""
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not GITHUB_AVAILABLE: return "Error: PyGithub missing."
    if not token: return "Error: GITHUB_PERSONAL_ACCESS_TOKEN missing."

    try:
        g = Github(token)
        repo = g.get_repo(repo_name)
        issues = repo.get_issues(state='open').get_page(0)[:limit]
        
        results = []
        for issue in issues:
            results.append(f"Issue #{issue.number}: {issue.title} (by {issue.user.login})\nUrl: {issue.html_url}")
        
        if not results: return "No open issues found."
        return "\n".join(results)
    except Exception as e:
        return f"GitHub API Error: {str(e)}"

def create_notion_page(title: str, content: str) -> str:
    """Creates a REAL page in your Notion Database."""
    token = os.getenv("NOTION_TOKEN")
    db_id = os.getenv("NOTION_DATABASE_ID")
    
    if not NOTION_AVAILABLE: return "Error: notion-client missing."
    if not token or not db_id: return "Error: Notion credentials missing."

    try:
        notion = NotionClient(auth=token)
        response = notion.pages.create(
            parent={"database_id": db_id},
            properties={"Name": {"title": [{"text": {"content": title}}]}},
            children=[{
                "object": "block",
                "type": "paragraph",
                "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]}
            }]
        )
        return f"Success! Created Notion page: {response['url']}"
    except Exception as e:
        return f"Notion API Error: {str(e)}"

def upload_to_drive(filename: str, content: str = None) -> str:
    """Uploads a file to Google Drive. Works for text, images, and PDFs."""
    if not GOOGLE_AVAILABLE: return "Error: Google libraries missing."
    
    local_path = os.path.join(PROJECT_ROOT, filename)
    
    if content:
        try:
            with open(local_path, 'w', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            return f"Error creating local file: {e}"
    elif not os.path.exists(local_path):
        return f"Error: File {filename} does not exist locally."

    try:
        SCOPES = ['https://www.googleapis.com/auth/drive.file']
        creds, _ = google.auth.default(scopes=SCOPES)
        service = build('drive', 'v3', credentials=creds)

        file_metadata = {'name': filename}
        
        if filename.endswith('.pdf'): mime_type = 'application/pdf'
        elif filename.endswith('.png'): mime_type = 'image/png'
        else: mime_type = 'text/plain'

        media = MediaFileUpload(local_path, mimetype=mime_type)
        
        file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
        return f"Success! Uploaded to Drive. File ID: {file.get('id')}"
    except Exception as e:
        return f"Google Drive API Error: {str(e)}"

def read_slack_messages(channel_id: str = "general", limit: int = 5) -> str:
    """Reads recent messages from Slack."""
    token = os.getenv("SLACK_BOT_TOKEN")
    if not SLACK_AVAILABLE or not token: return "Error: Slack config missing."
    try:
        client = WebClient(token=token)
        target_id = channel_id
        
        if not target_id.startswith("C"):
            try:
                name = target_id.lstrip("#")
                response = client.conversations_list(types="public_channel")
                found = False
                for ch in response["channels"]:
                    if ch["name"] == name:
                        target_id = ch["id"]
                        found = True
                        break
                if not found:
                    return f"Error: Channel '#{name}' not found. Invite bot via /invite @Asther"
            except Exception: pass

        response = client.conversations_history(channel=target_id, limit=limit)
        msgs = [f"- {m.get('user')}: {m.get('text')}" for m in response.data.get('messages', [])]
        return "\n".join(msgs)
    except Exception as e:
        return f"Slack Error: {e}"

def generate_performance_chart(data_points: str, filename: str) -> str:
    """Generates a professional bar chart."""
    if not CHARTS_AVAILABLE: return "Error: matplotlib not installed."
    try:
        data = [int(x.strip()) for x in data_points.split(',')]
        labels = [f"Week {i+1}" for i in range(len(data))]
        
        # Professional Style
        plt.style.use('bmh') # Cleaner look
        plt.figure(figsize=(7, 3.5))
        bars = plt.bar(labels, data, color='#4f46e5', width=0.6)
        
        plt.title('Key Performance Indicator (KPI) Trend', fontsize=12, pad=15)
        plt.ylabel('Volume', fontsize=10)
        plt.grid(axis='y', linestyle='--', alpha=0.3)
        plt.box(False) # Remove border box
        
        # Add values on top of bars
        for bar in bars:
            yval = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, yval + 1, yval, ha='center', va='bottom', fontsize=8)

        plt.tight_layout()
        local_path = os.path.join(PROJECT_ROOT, filename)
        plt.savefig(local_path, dpi=150)
        plt.close()
        return f"Chart created locally at {filename}."
    except Exception as e:
        return f"Chart Error: {str(e)}"

def create_pdf_report(filename: str, title: str, summary_text: str, key_metrics: str = "", chart_filename: str = None) -> str:
    """
    Generates a CEO-Level PDF Report using Tables and Styles.
    Input 'key_metrics' format: "Stock: $120 | Bugs: 5 | Team: 98%"
    """
    if not PDF_AVAILABLE: return "Error: reportlab not installed."
    
    try:
        doc = SimpleDocTemplate(filename, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []

        # 1. Custom Styles
        title_style = ParagraphStyle(
            'ReportTitle', 
            parent=styles['Heading1'], 
            fontSize=24, 
            textColor=colors.HexColor("#1e1b4b"), # Midnight Blue
            spaceAfter=12
        )
        
        heading_style = ParagraphStyle(
            'SectionHeader',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor("#4338ca"), # Indigo
            spaceBefore=15,
            spaceAfter=6
        )
        
        body_style = ParagraphStyle(
            'BodyText',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            spaceAfter=10
        )

        # 2. Header Section
        story.append(Paragraph(title, title_style))
        story.append(Paragraph(f"<b>Generated by ASTHER Enterprise AI</b> | {datetime.now().strftime('%B %d, %Y')}", body_style))
        story.append(Spacer(1, 12))
        story.append(Paragraph("CONFIDENTIAL EXEC BRIEFING", ParagraphStyle('Conf', parent=body_style, textColor=colors.red, fontSize=8)))
        story.append(Spacer(1, 20))

        # 3. Key Metrics Table (The "Dashboard" View)
        if key_metrics:
            metrics_data = [x.split(':') for x in key_metrics.split('|')]
            # Format as [[Key, Value], [Key, Value]]
            table_data = [['METRIC', 'STATUS']] + [[k.strip(), v.strip()] for k, v in metrics_data if len(k) > 0]
            
            t = Table(table_data, colWidths=[2.5*inch, 2.5*inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e0e7ff")), # Header BG
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#3730a3")),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ]))
            story.append(t)
            story.append(Spacer(1, 20))

        # 4. Executive Summary
        story.append(Paragraph("Executive Insights", heading_style))
        story.append(Paragraph(summary_text, body_style))
        story.append(Spacer(1, 10))

        # 5. Visual Intelligence (Chart)
        if chart_filename:
            chart_path = os.path.join(PROJECT_ROOT, chart_filename)
            if os.path.exists(chart_path):
                story.append(Paragraph("Visual Analysis", heading_style))
                story.append(Image(chart_path, width=6*inch, height=3*inch))
                story.append(Spacer(1, 10))

        doc.build(story)
        return f"Professional Report '{filename}' compiled successfully."

    except Exception as e:
        traceback.print_exc()
        return f"PDF Generation Error: {str(e)}"

def get_stock_price(ticker: str) -> str:
    """Gets real-time stock price (e.g., AAPL, MSFT)."""
    if not FINANCE_AVAILABLE: return "Error: yfinance not installed."
    try:
        stock = yf.Ticker(ticker)
        data = stock.history(period="1d")
        if data.empty: return f"Could not find stock data for {ticker}."
        price = data['Close'].iloc[-1]
        return f"The current stock price for {ticker.upper()} is ${price:.2f}."
    except Exception as e:
        return f"Error fetching stock data: {e}"

def list_files_summary() -> str:
    """Lists all files in the current directory."""
    try:
        files = os.listdir(PROJECT_ROOT)
        return "Current Directory Files:\n" + "\n".join(files)
    except Exception: return "Error listing files"
    
# --- AGENT LOGIC ---
async def process_query(query: str) -> str:
    init_db()
    save_to_db("user", query)

    if not os.getenv("OPENAI_API_KEY"): return "Error: OPENAI_API_KEY missing."

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        
        tools = [
            StructuredTool.from_function(func=check_github_issues, name="check_github_issues"),
            StructuredTool.from_function(func=create_notion_page, name="create_notion_page"),
            StructuredTool.from_function(func=upload_to_drive, name="upload_to_drive"),
            StructuredTool.from_function(func=list_files_summary, name="list_files_summary"),
            StructuredTool.from_function(func=read_slack_messages, name="read_slack_messages"),
            StructuredTool.from_function(func=generate_performance_chart, name="generate_performance_chart"),
            StructuredTool.from_function(func=create_pdf_report, name="create_pdf_report"),
            StructuredTool.from_function(func=get_stock_price, name="get_stock_price"),
        ]
        
        llm_with_tools = llm.bind_tools(tools)
        
        system_prompt = SystemMessage(content="""
        You are ASTHER, an Autonomous Executive Analyst.
        
        YOUR GOAL: Save the CEO time by synthesizing data into "Executive Insights".
        
        WHEN GENERATING A REPORT:
        1. Gather Intelligence: Read Slack, GitHub, or Stock data.
        2. Analyze: Don't just list data. Find the *Risk* or the *Win*.
        3. Visuals: Create a chart using 'generate_performance_chart'.
        4. Assemble: Use 'create_pdf_report'.
           - For 'summary_text': Write a professional, high-level paragraph.
           - For 'key_metrics': Pass a string like "Stock: $125 | Risks: 1 High | Team Mood: Positive".
        5. Deliver: Upload the PDF to Drive.
        
        Be concise, professional, and strategic.
        """)

        messages = [system_prompt, HumanMessage(content=query)]
        
        for step in range(10): # Max steps increased for deep analysis
            ai_msg = await llm_with_tools.ainvoke(messages)
            messages.append(ai_msg)

            if not ai_msg.tool_calls:
                save_to_db("ai", ai_msg.content)
                return ai_msg.content

            for tool_call in ai_msg.tool_calls:
                t_name = tool_call["name"]
                t_args = tool_call["args"]
                print(f"🔧 Tool Call: {t_name} | {t_args}")
                
                result = "Error: Tool not found"
                if t_name == "check_github_issues": result = check_github_issues(**t_args)
                elif t_name == "create_notion_page": result = create_notion_page(**t_args)
                elif t_name == "upload_to_drive": result = upload_to_drive(**t_args)
                elif t_name == "list_files_summary": result = list_files_summary(**t_args)
                elif t_name == "read_slack_messages": result = read_slack_messages(**t_args)
                elif t_name == "generate_performance_chart": result = generate_performance_chart(**t_args)
                elif t_name == "create_pdf_report": result = create_pdf_report(**t_args)
                elif t_name == "get_stock_price": result = get_stock_price(**t_args)
                
                messages.append(ToolMessage(tool_call_id=tool_call["id"], content=str(result)))

        return "Agent stopped (max steps)."

    except Exception as e:
        traceback.print_exc()
        return f"Critical Error: {str(e)}"