from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import asyncio
from apscheduler.schedulers.background import BackgroundScheduler

# Import the agent logic
from agent_runner import process_query

app = FastAPI()

# --- CORS SETTINGS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

# --- MORNING BRIEFING PROTOCOL ---
def morning_routine():
    print("⏰ Executing Morning Briefing Protocol...")
    # This runs the agent autonomously
    asyncio.run(process_query(
        "Generate a morning briefing: Check stock price for NVDA, read the last 3 Slack messages, and save a summary text file to Drive."
    ))

# Start the background scheduler
scheduler = BackgroundScheduler()
scheduler.add_job(morning_routine, 'cron', hour=8, minute=0) # Runs daily at 8:00 AM
scheduler.start()

@app.get("/")
def health_check():
    return {"status": "Asther Neural Core Online", "scheduler": "Active"}

@app.post("/chat")
async def chat_endpoint(request: QueryRequest):
    print(f"📥 Received query: {request.query}")
    try:
        response_text = await process_query(request.query)
        print(f"📤 Sending response: {response_text}")
        return {"response": response_text}
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Manual Trigger for Demo Video (Optional)
@app.post("/trigger-briefing")
async def manual_briefing():
    morning_routine()
    return {"status": "Morning Briefing Initiated"}

if __name__ == "__main__":
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)