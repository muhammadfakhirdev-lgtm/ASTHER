import os
from dotenv import load_dotenv
from github import Github
from slack_sdk import WebClient
from notion_client import Client as NotionClient

# Load keys
load_dotenv()

def test_github():
    print("\n--- 🐙 TESTING GITHUB ---")
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token:
        print("❌ ERROR: GITHUB_PERSONAL_ACCESS_TOKEN is missing in .env")
        return
    
    try:
        # Using auth=Token is the modern way, but simple init works for checking
        g = Github(token)
        user = g.get_user().login
        print(f"✅ GitHub Auth Success! Logged in as: {user}")
        
        # Test Repo Access - REPLACE WITH YOUR REPO
        repo_name = "muhammadfakhirdev-lgtm/project-titan" 
        try:
            repo = g.get_repo(repo_name)
            print(f"✅ Repo Found: {repo.full_name}")
            print(f"   - Open Issues: {repo.open_issues_count}")
        except Exception:
            print(f"❌ Repo Error: Could not find '{repo_name}'. Check spelling/permissions.")
            
    except Exception as e:
        print(f"❌ GitHub Connection Failed: {e}")

def test_slack():
    print("\n--- 💬 TESTING SLACK ---")
    token = os.getenv("SLACK_BOT_TOKEN")
    if not token:
        print("❌ ERROR: SLACK_BOT_TOKEN is missing in .env")
        return

    try:
        client = WebClient(token=token)
        auth = client.auth_test()
        print(f"✅ Slack Auth Success! Bot: {auth['user']}")
        
        # Test Channel Access
        try:
            response = client.conversations_list(types="public_channel")
            found = False
            for ch in response["channels"]:
                if ch["name"] == "social":
                    print(f"✅ Found Channel #social (ID: {ch['id']})")
                    found = True
                    break
            if not found:
                print("❌ Channel #social not found. Did you create it?")
        except Exception as e:
             print(f"❌ Channel Error: {e}")

    except Exception as e:
        print(f"❌ Slack Connection Failed: {e}")

def test_notion():
    print("\n--- 📝 TESTING NOTION ---")
    token = os.getenv("NOTION_TOKEN")
    db_id = os.getenv("NOTION_DATABASE_ID")
    
    if not token:
        print("❌ ERROR: NOTION_TOKEN is missing.")
        return
    if not db_id:
        print("❌ ERROR: NOTION_DATABASE_ID is missing.")
        return

    try:
        notion = NotionClient(auth=token)
        # Try retrieving the database to verify access
        db = notion.databases.retrieve(database_id=db_id)
        db_title = db['title'][0]['text']['content'] if db['title'] else "Untitled"
        print(f"✅ Notion Auth Success!")
        print(f"   - Connected to Database: '{db_title}'")
        
    except Exception as e:
        print(f"❌ Notion Connection Failed: {e}")
        print("   (Hint: Did you share the Database with the 'Asther' integration in Notion?)")

if __name__ == "__main__":
    test_github()
    test_slack()
    test_notion()