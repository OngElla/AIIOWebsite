import requests

# 1. Your live Vercel URL
BASE_URL = "https://aiiowebsite.vercel.app"

# 2. Start a session to handle cookies/login
session = requests.Session()

# 3. Log in as an employee
login_response = session.post(
    f"{BASE_URL}/api/login",
    json={"username": "admin", "password": "password123"}
)

if login_response.json().get("success"):
    print("Logged in successfully!")
    
    # 4. Define the post payload
    new_post = {
        "title": "AI Framework Update from VS Code",
        "author": "ChatGPT Automation",
        "category": "Framework",
        "content": "This post was created automatically from VS Code using #Python and #MongoDB!"
    }
    
    # 5. Send the post directly to your live Vercel API
    post_response = session.post(f"{BASE_URL}/api/post", json=new_post)
    print("Post Response:", post_response.json())
else:
    print("Login failed:", login_response.json())