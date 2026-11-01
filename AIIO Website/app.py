from flask import Flask, render_template, request, jsonify, session
from datetime import datetime
import os
from pymongo import MongoClient
import certifi
import json
from daily_email import register_daily_email

app = Flask(__name__)
app.secret_key = 'aiio_super_secret_key_2026'

API_SECRET_KEY = "aiio_automation_secret_key_2026"

def get_db_collection():
    MONGO_URI = os.environ.get('MONGODB_URI')
    if not MONGO_URI:
        raise ValueError("The MONGODB_URI environment variable is missing on Vercel.")
    
    client = MongoClient(MONGO_URI, tlsCAFile=certifi.where(), serverSelectionTimeoutMS=5000)
    return client['aiio_database']['posts']

def get_local_posts():
    """Keep the local preview useful when MongoDB is not configured."""
    posts_path = os.path.join(app.root_path, 'posts.json')
    with open(posts_path, 'r', encoding='utf-8') as posts_file:
        return json.load(posts_file)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    return jsonify({'role': session.get('role', 'guest')})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get('username', '')).strip().lower()
    password = str(data.get('password', '')).strip()
    
    if username == 'admin' and password == 'password123':
        session['role'] = 'employee'
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Invalid credentials.'})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/posts')
def get_posts():
    if not os.environ.get('MONGODB_URI'):
        posts = get_local_posts()
        posts.sort(key=lambda x: x.get('id', 0), reverse=True)
        return jsonify(posts)

    try:
        posts_collection = get_db_collection()
        posts = list(posts_collection.find({}, {'_id': 0}))
        posts.sort(key=lambda x: x.get('id', 0), reverse=True)
        return jsonify(posts)
    except Exception as e:
        error_post = {
            "id": 999,
            "title": "Database Connection Error",
            "author": "System Diagnostics",
            "category": "Error",
            "content": f"MongoDB failed to connect. Exact error:\n\n{str(e)}",
            "timestamp": "Just now",
            "comments": []
        }
        return jsonify([error_post])

@app.route('/api/post', methods=['POST'])
def create_post():
    api_key = request.headers.get('X-API-Key')
    if session.get('role') != 'employee' and api_key != API_SECRET_KEY:
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    try:
        posts_collection = get_db_collection()
        data = request.get_json(silent=True) or {}
        
        last_post = posts_collection.find_one(sort=[("id", -1)])
        new_id = (last_post['id'] + 1) if last_post else 1

        new_post = {
            'id': new_id,
            'title': data.get('title'),
            'author': data.get('author'),
            'category': data.get('category'),
            'content': data.get('content'),
            'image': data.get('image'),
            'image_alt': data.get('image_alt'),
            'source_key': data.get('source_key'),
            'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p"),
            'comments': []
        }
        
        posts_collection.insert_one(new_post)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': f'DB Error: {str(e)}'})

@app.route('/api/post/<int:post_id>', methods=['PATCH'])
def update_post(post_id):
    api_key = request.headers.get('X-API-Key')
    if session.get('role') != 'employee' and api_key != API_SECRET_KEY:
        return jsonify({'success': False, 'message': 'Access Denied'})

    try:
        posts_collection = get_db_collection()
        data = request.get_json(silent=True) or {}
        allowed_fields = {
            'title', 'author', 'category', 'content', 'image', 'image_alt', 'source_key'
        }
        updates = {key: data[key] for key in allowed_fields if key in data}
        if not updates:
            return jsonify({'success': False, 'message': 'No supported fields provided.'})

        result = posts_collection.update_one({'id': post_id}, {'$set': updates})
        if result.matched_count == 0:
            return jsonify({'success': False, 'message': 'Post not found.'})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': f'DB Error: {str(e)}'})

@app.route('/api/post/delete/<int:post_id>', methods=['POST', 'DELETE'])
def delete_post(post_id):
    if session.get('role') != 'employee':
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    try:
        posts_collection = get_db_collection()
        posts_collection.delete_one({'id': post_id})
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/post/comment/<int:post_id>', methods=['POST'])
def add_comment(post_id):
    data = request.get_json(silent=True) or {}
    comment_text = str(data.get('text', '')).strip()
    
    if not comment_text:
        return jsonify({'success': False, 'message': 'Comment text cannot be empty.'})
        
    try:
        posts_collection = get_db_collection()
        new_comment = {
            'text': comment_text,
            'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p")
        }
        
        result = posts_collection.update_one(
            {'id': post_id},
            {'$push': {'comments': new_comment}}
        )
        
        if result.modified_count > 0:
            return jsonify({'success': True})
        return jsonify({'success': False, 'message': 'Post not found.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

register_daily_email(app, get_db_collection)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
