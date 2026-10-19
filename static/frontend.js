const appDiv = document.getElementById('app');
let currentUserRole = 'guest'; 

async function initApp() {
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        currentUserRole = data.role;
    } catch (e) {
        console.error("Server connection error:", e);
    }
    showFeed();
}

function getNavbar() {
    let buttons = '';
    
    if (currentUserRole === 'employee') {
        buttons = `
            <button class="btn btn-tech-outline btn-sm ms-2 px-3" onclick="showCreatePost()">+ Create Post</button>
            <button class="btn btn-outline-danger btn-sm ms-2 px-3" onclick="logout()">Logout</button>
        `;
    } else {
        buttons = `<button class="btn btn-tech-outline btn-sm ms-2 px-3" onclick="showLogin()">Employee Portal</button>`;
    }

    return `
        <nav class="navbar navbar-expand-lg sticky-top tech-navbar shadow-lg mb-4">
            <div class="container">
                <a class="navbar-brand d-flex align-items-center" href="#" onclick="showFeed(); return false;">
                    <img src="/static/logo.png" alt="AIIO Logo" class="logo-img-large me-3">
                    <div>
                        <div class="brand-title fs-3 leading-tight">AIIO Hub</div>
                        <small class="text-info font-monospace" style="font-size: 0.75rem; letter-spacing: 1px;">ARTIFICIAL INTELLIGENCE INTEGRATION OFFICE</small>
                    </div>
                </a>
                <div class="ms-auto">${buttons}</div>
            </div>
        </nav>
    `;
}

async function showFeed() {
    try {
        const response = await fetch('/api/posts');
        const posts = await response.json();
        
        let feedHTML = getNavbar() + `<div class="container"><div class="row justify-content-center"><div class="col-md-8">`;
        feedHTML += `
            <div class="p-4 mb-4 hero-banner text-center">
                <h2 class="m-0 fw-bold brand-title">AI Projects & Framework Announcements</h2>
                <p class="text-slate-400 mt-2 mb-0" style="color: #94a3b8;">Official updates from the Artificial Intelligence Integration Office</p>
            </div>`;
        
        if (posts.length === 0) {
            feedHTML += `<div class="alert alert-dark text-center text-slate-300 border-secondary">No announcements published yet.</div>`;
        }

        posts.forEach(post => {
            let deleteBtn = '';
            if (currentUserRole === 'employee') {
                deleteBtn = `
                    <button class="btn btn-outline-danger btn-sm" onclick="confirmDelete(${post.id})">
                        🗑️ Delete Post
                    </button>
                `;
            }

            let commentsListHTML = '';
            const comments = post.comments || [];
            
            if (comments.length > 0) {
                comments.forEach(c => {
                    commentsListHTML += `
                        <div class="p-2 mb-2 comment-box">
                            <div class="d-flex justify-content-between align-items-center">
                                <span class="m-0 text-slate-200 fs-6">${c.text}</span>
                                <small class="text-info ms-2" style="font-size: 0.75rem;">${c.timestamp}</small>
                            </div>
                        </div>
                    `;
                });
            } else {
                commentsListHTML = `<p class="text-slate-400 fst-italic mb-0" style="font-size: 0.85rem; color: #94a3b8;">No comments yet. Share your thoughts below!</p>`;
            }

            feedHTML += `
                <div class="card mb-4 card-tech">
                    <div class="card-body p-4">
                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <span class="badge badge-tech fs-6">${post.category}</span>
                            <small class="text-info font-monospace">${post.timestamp}</small>
                        </div>
                        <h3 class="card-title text-white fw-bold mb-2">${post.title}</h3>
                        <h6 class="card-subtitle mb-3 text-info opacity-75">Published by: <strong>${post.author}</strong></h6>
                        <p class="card-text fs-5 text-slate-200" style="white-space: pre-wrap; color: #e2e8f0;">${post.content}</p>
                        
                        ${deleteBtn ? `<div class="text-end border-top border-secondary pt-2 mb-3">${deleteBtn}</div>` : ''}

                        <!-- COMMENTS SECTION -->
                        <div class="border-top border-secondary pt-3 mt-4">
                            <h6 class="fw-bold text-info mb-3">💬 Discussion (${comments.length})</h6>
                            <div class="mb-3">${commentsListHTML}</div>

                            <!-- Comment Form -->
                            <form onsubmit="handleCommentSubmit(event, ${post.id})" class="mt-3">
                                <div class="row g-2">
                                    <div class="col-md-9">
                                        <input type="text" id="comment-text-${post.id}" class="form-control form-control-tech form-control-sm py-2" placeholder="Write a comment..." required>
                                    </div>
                                    <div class="col-md-3">
                                        <button type="submit" class="btn btn-tech-primary btn-sm py-2 w-100">Comment</button>
                                    </div>
                                </div>
                            </form>
                        </div>

                    </div>
                </div>`;
        });
        
        feedHTML += `</div></div></div>`;
        appDiv.innerHTML = feedHTML;
    } catch (e) {
        appDiv.innerHTML = getNavbar() + `<div class="container alert alert-danger text-center">Unable to load feed from server.</div>`;
    }
}

async function handleCommentSubmit(event, postId) {
    event.preventDefault();
    
    const textInput = document.getElementById(`comment-text-${postId}`).value;

    try {
        const response = await fetch(`/api/post/comment/${postId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: textInput })
        });
        
        const result = await response.json();
        if (result.success) {
            showFeed();
        } else {
            alert(result.message);
        }
    } catch (err) {
        alert("Failed to submit comment. Check server connection.");
    }
}

function showLogin() {
    appDiv.innerHTML = getNavbar() + `
        <div class="container mt-4">
            <div class="row justify-content-center">
                <div class="col-md-5 card card-tech p-4">
                    <div class="text-center mb-4">
                        <img src="/static/logo.png" alt="AIIO Logo" class="logo-img-large mb-2">
                        <h4 class="fw-bold brand-title">Employee Portal</h4>
                    </div>
                    <div id="login-error" class="alert alert-danger d-none"></div>
                    <form onsubmit="handleLoginSubmit(event)">
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Username</label>
                            <input type="text" id="login-username" class="form-control form-control-tech py-2" placeholder="admin" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Password</label>
                            <input type="password" id="login-password" class="form-control form-control-tech py-2" placeholder="password123" required>
                        </div>
                        <button type="submit" class="btn btn-tech-primary w-100 py-2 fs-5 mt-2">Sign In</button>
                    </form>
                </div>
            </div>
        </div>`;
}

async function handleLoginSubmit(event) {
    event.preventDefault();
    
    const usernameInput = document.getElementById('login-username').value;
    const passwordInput = document.getElementById('login-password').value;
    const errorDiv = document.getElementById('login-error');
    
    errorDiv.classList.add('d-none');

    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: usernameInput, password: passwordInput })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentUserRole = 'employee';
            showFeed();
        } else {
            errorDiv.innerText = result.message;
            errorDiv.classList.remove('d-none');
        }
    } catch (err) {
        errorDiv.innerText = "Error reaching server. Check VS Code terminal.";
        errorDiv.classList.remove('d-none');
    }
}

function showCreatePost() {
    appDiv.innerHTML = getNavbar() + `
        <div class="container">
            <div class="row justify-content-center">
                <div class="col-md-8 card card-tech p-4">
                    <h3 class="mb-3 brand-title">Publish AIIO Announcement</h3>
                    <form onsubmit="handlePostSubmit(event)">
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Post Title</label>
                            <input type="text" id="post-title" class="form-control form-control-tech" placeholder="Title" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Author Name</label>
                            <input type="text" id="post-author" class="form-control form-control-tech" placeholder="e.g. AIIO Staff" required>
                        </div>
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Category</label>
                            <select id="post-category" class="form-select form-control-tech">
                                <option value="Framework">AI Framework</option>
                                <option value="Project">Project Update</option>
                                <option value="News">General News</option>
                                <option value="Announcement">Announcement</option>
                            </select>
                        </div>
                        <div class="mb-3">
                            <label class="form-label text-slate-300">Content</label>
                            <textarea id="post-content" class="form-control form-control-tech" rows="5" placeholder="Details..." required></textarea>
                        </div>
                        <button type="submit" class="btn btn-tech-primary btn-lg w-100">Publish to Feed</button>
                    </form>
                </div>
            </div>
        </div>`;
}

async function handlePostSubmit(event) {
    event.preventDefault();

    const postData = {
        title: document.getElementById('post-title').value,
        author: document.getElementById('post-author').value,
        category: document.getElementById('post-category').value,
        content: document.getElementById('post-content').value
    };

    await fetch('/api/post', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(postData)
    });
    
    showFeed();
}

async function confirmDelete(postId) {
    if (confirm("Are you sure you want to delete this post?")) {
        await fetch(`/api/post/delete/${postId}`, { method: 'POST' });
        showFeed();
    }
}

async function logout() {
    await fetch('/api/logout', { method: 'POST' });
    currentUserRole = 'guest';
    showFeed();
}

initApp();