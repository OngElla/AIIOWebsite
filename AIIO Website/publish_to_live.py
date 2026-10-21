import requests

# Your live Vercel production URL
BASE_URL = "https://aiiowebsite.vercel.app"

# API secret key matching app.py
API_KEY = "aiio_automation_secret_key_2026"

# Payload options: 'Announcement', 'AI Frameworks', or 'Mapúa Projects'
new_post = {
    "title": "Automated Framework Release",
    "author": "ChatGPT Automation",
    "category": "AI Frameworks",
    "content": "This post was created automatically without GitHub commits or redeploying Vercel! #Automation #Python"
}

headers = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY
}

response = requests.post(f"{BASE_URL}/api/post", json=new_post, headers=headers)

if response.status_code == 200 and response.json().get("success"):
    print("Success! Post published instantly to MongoDB Atlas and live on Vercel.")
else:
    print("Failed to post:", response.text)