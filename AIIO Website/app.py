from flask import Flask, render_template, request, jsonify, session
from datetime import datetime
import os
from pymongo import MongoClient

app = Flask(__name__)
app.secret_key = 'aiio_super_secret_key_2026'

# Connect to MongoDB using the environment variable from Vercel
MONGO_URI = os.environ.get('MONGODB_URI')
client = MongoClient(MONGO_URI)
db = client['aiio_database']
posts_collection = db['posts']

# Initialize default post if database is completely empty
if posts_collection.count_documents({}) == 0:
    posts_collection.insert_one({
        'id': 1,
        'title': 'AIIO Hub Officially Launched',
        'author': 'AIIO Administration',
        'category': 'Announcement',
        'content': 'Welcome to the AIIO Hub! This platform is used to share AI frameworks, project updates, and guidelines for Mapúa students and administration.',
        'timestamp': '2026-10-12 10:00 AM',
        'comments': []
    })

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
    # Fetch all posts from MongoDB, excluding the internal MongoDB '_id' field
    posts = list(posts_collection.find({}, {'_id': 0}))
    # Sort by ID descending (newest first)
    posts.sort(key=lambda x: x.get('id', 0), reverse=True)
    return jsonify(posts)

@app.route('/api/post', methods=['POST'])
def create_post():
    if session.get('role') != 'employee':
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    data = request.get_json(silent=True) or {}
    
    # Find the highest existing ID to increment
    last_post = posts_collection.find_one(sort=[("id", -1)])
    new_id = (last_post['id'] + 1) if last_post else 1

    new_post = {
        'id': new_id,
        'title': data.get('title'),
        'author': data.get('author'),
        'category': data.get('category'),
        'content': data.get('content'),
        'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p"),
        'comments': []
    }
    
    posts_collection.insert_one(new_post)
    return jsonify({'success': True})

@app.route('/api/post/delete/<int:post_id>', methods=['POST', 'DELETE'])
def delete_post(post_id):
    if session.get('role') != 'employee':
        return jsonify({'success': False, 'message': 'Access Denied'})
        
    posts_collection.delete_one({'id': post_id})
    return jsonify({'success': True})

@app.route('/api/post/comment/<int:post_id>', methods=['POST'])
def add_comment(post_id):
    data = request.get_json(silent=True) or {}
    comment_text = str(data.get('text', '')).strip()
    
    if not comment_text:
        return jsonify({'success': False, 'message': 'Comment text cannot be empty.'})
        
    new_comment = {
        'text': comment_text,
        'timestamp': datetime.now().strftime("%Y-%m-%d %I:%M %p")
    }
    
    # Push the new comment directly into the post's comments array in MongoDB
    result = posts_collection.update_one(
        {'id': post_id},
        {'$push': {'comments': new_comment}}
    )
    
    if result.modified_count > 0:
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Post not found.'})

if __name__ == '__main__':
    app.run(debug=True, port=5000)