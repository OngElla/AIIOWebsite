from flask import Flask, render_template, request, jsonify, session
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = 'aiio_super_secret_key_2026'

DATA_FILE = 'posts.json'

def load_posts():
    if not os.path.exists(DATA_FILE):
        initial_posts = [
            {
                'id': 1,
                'title': 'AIIO Hub Officially Launched',
                'author': 'AIIO Administration',
                'category': 'Announcement',
                'content': 'Welcome to the AIIO Hub! This platform is used to share AI frameworks, project updates, and guidelines for Mapúa students and administration.',
                'timestamp': '2026-10-12 10:00 AM',
                'comments': [
                    {
                        'id': 1,
                        'text': 'Excited to see the AI frameworks!',
                        'timestamp': '2026-10-12 10:15 AM'
                    }
                ]
            }
        ]
        save_posts(initial_posts)
        return initial_posts
    
    try:
        with open(DATA_FILE, 'r') as f:
            posts = json.load(f)
            for p in posts:
                if 'comments' not in p:
                    p['comments'] = []
            return posts
    except Exception:
        return []

def save_posts(posts):
    with open(DATA_FILE, 'w') as f:
        json.dump(posts, f, indent=4)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    return jsonify({'role': session.get('role', 'guest')})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get('username', '')).strip()
    password = str(data.get('password', '')).strip()
    
    if username == 'admin' and password == 'password123':
        session['role'] = 'employee'
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'message': 'Invalid username or password.'})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/posts')
def get_posts():
    posts = load_posts()
    return jsonify(posts[::-1])

@app.route('/api/post', methods=['POST'])
def create_post():
    if session.get('role') != 'employee':
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    data = request.get_json(silent=True) or {}
    posts = load_posts()
    
    new_id = max([p['id'] for p in posts], default=0) + 1
    new_post = {
        'id': new_id,
        'title': data.get('title'),
        'author': data.get('author'),
        'category': data.get('category'),
        'content': data.get('content'),
        'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p"),
        'comments': []
    }
    
    posts.append(new_post)
    save_posts(posts)
    return jsonify({'success': True})

@app.route('/api/post/delete/<int:post_id>', methods=['POST', 'DELETE'])
def delete_post(post_id):
    if session.get('role') != 'employee':
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    posts = load_posts()
    updated_posts = [p for p in posts if p['id'] != post_id]
    save_posts(updated_posts)
    return jsonify({'success': True})

@app.route('/api/post/comment/<int:post_id>', methods=['POST'])
def add_comment(post_id):
    data = request.get_json(silent=True) or {}
    comment_text = str(data.get('text', '')).strip()
    
    if not comment_text:
        return jsonify({'success': False, 'message': 'Comment text cannot be empty.'})
        
    posts = load_posts()
    for post in posts:
        if post['id'] == post_id:
            if 'comments' not in post:
                post['comments'] = []
                
            comment_id = max([c.get('id', 0) for c in post['comments']], default=0) + 1
            post['comments'].append({
                'id': comment_id,
                'text': comment_text,
                'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p")
            })
            save_posts(posts)
            return jsonify({'success': True})
            
    return jsonify({'success': False, 'message': 'Post not found.'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)