const appDiv = document.getElementById('app');
let currentUserRole = 'guest'; 
let currentHashtagFilter = null; // Tracks the currently clicked hashtag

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

// Scans all posts to extract, count, and sort the top hashtags
function getTrendingHashtags(posts) {
    const hashtagCounts = {};
    
    posts.forEach(post => {
        // Find all words starting with #
        const matches = post.content.match(/(#\w+)/g);
        if (matches) {
            // Ensure a post using the same hashtag twice only counts as 1 post for that hashtag
            const uniqueTags = [...new Set(matches.map(t => t.toLowerCase()))];
            uniqueTags.forEach(tag => {
                hashtagCounts[tag] = (hashtagCounts[tag] || 0) + 1;
            });
        }
    });

    // Convert to an array and sort by highest count
    const sortedTags = Object.keys(hashtagCounts).map(tag => ({
        tag: tag,
        count: hashtagCounts[tag]
    })).sort((a, b) => b.count - a.count);
    
    return sortedTags.slice(0, 5); // Return only the top 5 trending
}

// Toggles a hashtag filter on or off
function filterByHashtag(tag) {
    // If clicking the same tag, toggle it off. Otherwise, set it.
    currentHashtagFilter = (currentHashtagFilter === tag.toLowerCase()) ? null : tag.toLowerCase();
    showFeed();
}

function clearFilter() {
    currentHashtagFilter = null;
    showFeed();
}

function getNavbar() {
    let buttons = '';
    if (currentUserRole === 'employee') {
        buttons = `<button class="btn btn-outline-danger btn-sm ms-2 px-3" onclick="logout()">Logout</button>`;
    } else {
        buttons = `<button class="btn btn-tech-outline btn-sm ms-2 px-3" onclick="showLogin()">Employee Portal</button>`;
    }

    return `
        <nav class="navbar navbar-expand-lg sticky-top tech-navbar shadow-lg mb-4">
            <div class="container">
                <a class="navbar-brand d-flex align-items-center" href="#" onclick="clearFilter(); return false;">
                    <img src="/static/logo.png" alt="AIIO Logo" class="logo-img-large me-3">
                    <div>
                        <div class="brand-title fs-4 leading-tight">AIIO Hub</div>
                        <small class="text-info font-monospace" style="font-size: 0.65rem; letter-spacing: 1px;">ARTIFICIAL INTELLIGENCE INTEGRATION OFFICE</small>
                    </div>
                </a>
                <div class="ms-auto">${buttons}</div>
            </div>
        </nav>
    `;
}

function getLeftSidebar() {
    const isEmp = currentUserRole === 'employee';
    return `
        <div class="col-lg-3 d-none d-lg-block">
            <div class="card card-tech p-3 sidebar-sticky">
                <div class="text-center mb-3">
                    <div class="rounded-circle d-inline-flex align-items-center justify-content-center avatar-circle mb-2 shadow">
                        ${isEmp ? '👨‍💻' : '👤'}
                    </div>
                    <h5 class="text-white fw-bold mb-1">${isEmp ? 'AIIO Admin' : 'Guest User'}</h5>
                    <span class="badge ${isEmp ? 'bg-primary' : 'bg-secondary'} px-3">${isEmp ? 'Employee' : 'Student / Visitor'}</span>
                </div>
                <hr class="border-secondary opacity-50">
                <ul class="nav flex-column gap-2">
                    <li class="nav-item">
                        <a class="nav-link text-slate-300 rounded nav-hover d-flex align-items-center" href="#" onclick="clearFilter(); return false;">
                            <span class="me-2 fs-5">🏠</span> Home Feed
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link text-slate-300 rounded nav-hover d-flex align-items-center" href="#">
                            <span class="me-2 fs-5">📚</span> AI Frameworks
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link text-slate-300 rounded nav-hover d-flex align-items-center" href="#">
                            <span class="me-2 fs-5">⚙️</span> Mapúa Projects
                        </a>
                    </li>
                </ul>
            </div>
        </div>
    `;
}

// Dynamically draws the Right Sidebar based on the scanned posts
function getRightSidebar(trendingTags) {
    let tagsHTML = '';
    
    if (trendingTags.length > 0) {
        trendingTags.forEach(t => {
            // Highlight the tag if it is currently being used as a filter
            const isActive = currentHashtagFilter === t.tag;
            const activeBorder = isActive ? 'border-info' : 'border-secondary';
            const bgHover = isActive ? 'rgba(56, 189, 248, 0.1)' : '#0f172a';

            tagsHTML += `
                <div class="p-2 rounded border ${activeBorder} tag-hover" style="background-color: ${bgHover};" onclick="filterByHashtag('${t.tag}')">
                    <small class="text-info d-block fw-bold">${t.tag}</small>
                    <span class="text-slate-400" style="font-size: 0.80rem;">${t.count} post${t.count > 1 ? 's' : ''}</span>
                </div>
            `;
        });
    } else {
        tagsHTML = `<p class="text-slate-400" style="font-size: 0.85rem;">Post with a #hashtag to see it trending here!</p>`;
    }

    return `
        <div class="col-lg-3 d-none d-lg-block">
            <div class="card card-tech p-3 sidebar-sticky">
                <h6 class="text-info fw-bold mb-3">🔥 Trending AI Topics</h6>
                <div class="d-flex flex-column gap-2">
                    ${tagsHTML}
                </div>
                <hr class="border-secondary opacity-50 my-3">
                <h6 class="text-slate-300 fw-bold mb-2 fs-6">System Status</h6>
                <div class="d-flex align-items-center gap-2">
                    <span class="bg-success rounded-circle shadow" style="width: 10px; height: 10px; box-shadow: 0 0 8px #22c55e !important;"></span>
                    <span class="text-slate-400" style="font-size: 0.85rem;">All systems operational</span>
                </div>
            </div>
        </div>
    `;
}

function getInlinePostCreator() {
    if (currentUserRole !== 'employee') return '';
    return `
        <div class="card card-tech p-3 mb-4" style="border-color: #38bdf8; box-shadow: 0 0 15px rgba(56, 189, 248, 0.15);">
            <div class="d-flex align-items-center mb-3">
                <span class="fs-4 me-2">📝</span>
                <h5 class="text-white m-0 fw-bold">Share an AI Update</h5>
            </div>
            <form onsubmit="handlePostSubmit(event)">
                <input type="text" id="post-title" class="form-control form-control-tech form-control-sm mb-2" placeholder="Post Title..." required>
                <div class="row g-2 mb-2">
                    <div class="col-md-6">
                        <input type="text" id="post-author" class="form-control form-control-tech form-control-sm" placeholder="Author Name" required>
                    </div>
                    <div class="col-md-6">
                        <select id="post-category" class="form-select form-control-tech form-control-sm">
                            <option value="Framework">AI Framework</option>
                            <option value="Project">Project Update</option>
                            <option value="News">General News</option>
                            <option value="Announcement">Announcement</option>
                        </select>
                    </div>
                </div>
                <textarea id="post-content" class="form-control form-control-tech form-control-sm mb-3" rows="3" placeholder="What's happening? Be sure to use #hashtags..." required></textarea>
                <input type="text" id="post-image" class="form-control form-control-tech form-control-sm mb-2" placeholder="Image URL (optional)">
                <input type="text" id="post-image-alt" class="form-control form-control-tech form-control-sm mb-2" placeholder="Image alternative text (optional)">
                <input type="text" id="post-image-caption" class="form-control form-control-tech form-control-sm mb-3" placeholder="Image caption (optional)">
                <div class="text-end">
                    <button type="submit" class="btn btn-tech-primary btn-sm px-4 fw-bold">Publish Post</button>
                </div>
            </form>
        </div>
    `;
}

async function showFeed() {
    try {
        const response = await fetch('/api/posts');
        const allPosts = await response.json();
        
        // Find trending tags BEFORE filtering so the sidebar always shows all trends
        const trendingTags = getTrendingHashtags(allPosts);
        
        // Filter posts if a hashtag is clicked
        let postsToDisplay = allPosts;
        if (currentHashtagFilter) {
            postsToDisplay = allPosts.filter(post => 
                post.content.toLowerCase().includes(currentHashtagFilter)
            );
        }

        let feedHTML = getNavbar() + `<div class="container"><div class="row">`;
        
        feedHTML += getLeftSidebar();
        
        feedHTML += `<div class="col-lg-6 col-md-12">`;
        feedHTML += getInlinePostCreator();

        // Show an active filter banner if someone clicked a tag
        if (currentHashtagFilter) {
            feedHTML += `
                <div class="alert mb-4 d-flex justify-content-between align-items-center" style="background-color: rgba(56,189,248,0.1); border: 1px solid #38bdf8; color: #f8fafc; border-radius: 12px;">
                    <span>Showing posts for <strong class="text-info">${currentHashtagFilter}</strong></span>
                    <button class="btn btn-sm btn-outline-info py-0 px-2" onclick="clearFilter()">Clear Filter ✖</button>
                </div>
            `;
        }

        if (postsToDisplay.length === 0) {
            feedHTML += `<div class="alert alert-dark text-center text-slate-300 border-secondary">No announcements found.</div>`;
        }

        postsToDisplay.forEach(post => {
            let deleteBtn = '';
            if (currentUserRole === 'employee') {
                deleteBtn = `
                    <button class="btn btn-outline-danger btn-sm" onclick="confirmDelete(${post.id})">🗑️ Delete</button>
                `;
            }

            let commentsListHTML = '';
            const comments = post.comments || [];
            if (comments.length > 0) {
                comments.forEach(c => {
                    commentsListHTML += `
                        <div class="p-2 mb-2 comment-box">
                            <div class="d-flex justify-content-between align-items-center">
                                <span class="m-0 text-slate-200" style="font-size: 0.9rem;">${c.text}</span>
                                <small class="text-info ms-2" style="font-size: 0.70rem;">${c.timestamp}</small>
                            </div>
                        </div>
                    `;
                });
            } else {
                commentsListHTML = `<p class="fst-italic mb-0" style="font-size: 0.85rem; color: #94a3b8;">No comments yet. Share your thoughts!</p>`;
            }

            // MAGIC: Use Regex to replace plain text #hashtags with clickable span links inside the post content!
            const formattedContent = post.content.replace(/(#\w+)/g, `<span class="text-info fw-bold tag-hover" style="text-decoration: underline;" onclick="filterByHashtag('$1')">$1</span>`);
            const imageHTML = post.image ? `
                <figure class="framework-figure mb-4">
                    <img src="${post.image}" alt="${post.image_alt || post.title}" class="framework-image" loading="lazy">
                    ${post.image_caption ? `<figcaption class="framework-caption px-3 py-2">${post.image_caption}</figcaption>` : ''}
                </figure>
            ` : '';

            feedHTML += `
                <div class="card mb-4 card-tech">
                    <div class="card-body p-4">
                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <span class="badge badge-tech fs-6">${post.category}</span>
                            <small class="text-info font-monospace">${post.timestamp}</small>
                        </div>
                        <h4 class="card-title text-white fw-bold mb-2">${post.title}</h4>
                        <h6 class="card-subtitle mb-3 text-info opacity-75" style="font-size: 0.85rem;">Published by: <strong class="text-white">${post.author}</strong></h6>
                        ${imageHTML}
                        <p class="card-text fs-5 text-slate-200" style="white-space: pre-wrap; color: #e2e8f0; line-height: 1.6;">${formattedContent}</p>
                        
                        ${deleteBtn ? `<div class="text-end border-top border-secondary pt-2 mb-3">${deleteBtn}</div>` : ''}

                        <div class="border-top border-secondary pt-3 mt-4">
                            <h6 class="fw-bold text-info mb-3" style="font-size: 0.9rem;">💬 Discussion (${comments.length})</h6>
                            <div class="mb-3">${commentsListHTML}</div>

                            <form onsubmit="handleCommentSubmit(event, ${post.id})" class="mt-3">
                                <div class="d-flex gap-2">
                                    <input type="text" id="comment-text-${post.id}" class="form-control form-control-tech form-control-sm" placeholder="Write a comment..." required>
                                    <button type="submit" class="btn btn-tech-primary btn-sm px-3">Post</button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>`;
        });
        
        feedHTML += `</div>`; 
        
        // Pass the calculated tags to the Right Sidebar
        feedHTML += getRightSidebar(trendingTags);
        
        feedHTML += `</div></div>`; 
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
        if (result.success) showFeed();
        else alert(result.message);
    } catch (err) {
        alert("Failed to submit comment.");
    }
}

function showLogin() {
    appDiv.innerHTML = getNavbar() + `
        <div class="container mt-5">
            <div class="row justify-content-center">
                <div class="col-md-5 card card-tech p-4">
                    <div class="text-center mb-4">
                        <img src="/static/logo.png" alt="AIIO Logo" class="logo-img-large mb-3">
                        <h4 class="fw-bold brand-title">Employee Portal</h4>
                    </div>
                    <div id="login-error" class="alert alert-danger d-none"></div>
                    <form onsubmit="handleLoginSubmit(event)">
                        <div class="mb-3">
                            <label class="tech-label">Username</label>
                            <input type="text" id="login-username" class="form-control form-control-tech py-2" placeholder="admin" required autocomplete="off">
                        </div>
                        <div class="mb-3">
                            <label class="tech-label">Password</label>
                            <input type="password" id="login-password" class="form-control form-control-tech py-2" placeholder="password123" required autocomplete="off">
                        </div>
                        <button type="submit" class="btn btn-tech-primary w-100 py-2 fs-5 mt-3">Sign In</button>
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
        errorDiv.innerText = "Error reaching server.";
        errorDiv.classList.remove('d-none');
    }
}

async function handlePostSubmit(event) {
    event.preventDefault();
    const postData = {
        title: document.getElementById('post-title').value,
        author: document.getElementById('post-author').value,
        category: document.getElementById('post-category').value,
        content: document.getElementById('post-content').value,
        image: document.getElementById('post-image').value.trim() || null,
        image_alt: document.getElementById('post-image-alt').value.trim() || null,
        image_caption: document.getElementById('post-image-caption').value.trim() || null
    };

    await fetch('/api/post', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(postData)
    });
    
    // Clear any active filter so the user can see their new post
    currentHashtagFilter = null;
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
    currentHashtagFilter = null;
    showFeed();
}

initApp();
