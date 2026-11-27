let allPosts = [];
let currentCategoryFilter = 'ALL'; 
let currentHashtagFilter = null;
let userRole = 'guest';

document.addEventListener('DOMContentLoaded', () => {
    checkUserStatus();
    loadPosts();
    setupNavigation();
    setupPostForm();
    setupLoginForm();
});

// Sidebar Navigation Handling
function setupNavigation() {
    const navHome = document.getElementById('nav-home');
    const navFrameworks = document.getElementById('nav-frameworks');
    const navProjects = document.getElementById('nav-projects');

    if (navHome) {
        navHome.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav(navHome, 'ALL', 'Home Feed');
        });
    }

    if (navFrameworks) {
        navFrameworks.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav(navFrameworks, 'Framework', 'AI Frameworks');
        });
    }

    if (navProjects) {
        navProjects.addEventListener('click', (e) => {
            e.preventDefault();
            setActiveNav(navProjects, 'Mapúa Projects', 'Mapúa Projects');
        });
    }
}

function setActiveNav(navElement, category, pageTitle) {
    document.querySelectorAll('.sidebar-nav a').forEach(link => link.classList.remove('active'));
    if (navElement) navElement.classList.add('active');

    currentCategoryFilter = category;
    currentHashtagFilter = null; // Clear active hashtag search when switching main tabs

    const feedHeading = document.getElementById('feed-heading');
    if (feedHeading) feedHeading.textContent = pageTitle;

    renderPosts();
}

// Fetch posts from backend API
async function loadPosts() {
    try {
        const response = await fetch('/api/posts');
        allPosts = await response.json();
        renderPosts();
        renderTrendingHashtags();
    } catch (error) {
        console.error('Error fetching posts:', error);
    }
}

// Render posts matching the selected tab category or hashtag
function renderPosts() {
    const feedContainer = document.getElementById('posts-container');
    if (!feedContainer) return;

    let filtered = [...allPosts];

    // Filter by Category unless on 'ALL' (Home Feed)
    if (currentCategoryFilter !== 'ALL') {
        filtered = filtered.filter(post => {
            const cat = (post.category || '').toLowerCase();
            const target = currentCategoryFilter.toLowerCase();
            return cat === target || cat.includes(target) || target.includes(cat);
        });
    }

    // Filter by Hashtag if selected
    if (currentHashtagFilter) {
        filtered = filtered.filter(post => {
            return (post.content || '').toLowerCase().includes(currentHashtagFilter.toLowerCase());
        });
    }

    if (filtered.length === 0) {
        feedContainer.innerHTML = `
            <div class="empty-feed-card">
                <h3>No posts found</h3>
                <p>There are no announcements or updates published under this section yet.</p>
            </div>
        `;
        return;
    }

    feedContainer.innerHTML = filtered.map(post => createPostCardHTML(post)).join('');
}

// Render individual post HTML card
function createPostCardHTML(post) {
    const isEmployee = userRole === 'employee';
    const commentsHTML = (post.comments || []).map(c => `
        <div class="comment-item">
            <span class="comment-time">${escapeHTML(c.timestamp || '')}</span>
            <p class="comment-text">${escapeHTML(c.text)}</p>
        </div>
    `).join('');

    const formattedContent = escapeHTML(post.content || '').replace(/#(\w+)/g, '<span class="hashtag" onclick="filterByHashtag(\'$1\')">#$1</span>');
    const imageURL = safeImageURL(post.image);
    const frameworkImageHTML = imageURL ? `
        <figure class="post-framework-figure">
            <img class="post-framework-image" src="${escapeHTML(imageURL)}" alt="${escapeHTML(post.image_alt || `${post.title || 'AIIO framework'} visual framework`)}" loading="lazy">
        </figure>
    ` : '';

    const attachment = post.attachment;
    const attachmentHTML = attachment && /^\/api\/attachments\/[a-f0-9]{32}\/[A-Za-z0-9._-]+$/.test(attachment.url || '') ? `
        <p style="overflow-wrap:anywhere"><a href="${escapeHTML(attachment.url)}" download="${escapeHTML(attachment.name)}" style="color:var(--cyan-glow)">Download ${escapeHTML(attachment.name)}</a> (${Math.ceil(attachment.size / 1024)} KB)</p>
    ` : '';

    return `
        <div class="post-card" id="post-${post.id}">
            <div class="post-header">
                <span class="badge category-badge">${escapeHTML(post.category || 'General')}</span>
                <span class="post-time">${escapeHTML(post.timestamp || '')}</span>
            </div>
            <h2 class="post-title">${escapeHTML(post.title || '')}</h2>
            <div class="post-author">Published by: <strong>${escapeHTML(post.author || 'AIIO Team')}</strong></div>
            ${frameworkImageHTML}
            <div class="post-content">${formattedContent}</div>
            ${attachmentHTML}
            
            ${isEmployee ? `
                <div class="post-actions">
                    <button class="btn-delete" onclick="deletePost(${post.id})">
                        <i class="fas fa-trash"></i> Delete
                    </button>
                </div>
            ` : ''}

            <div class="comments-section">
                <h4>Discussion (${(post.comments || []).length})</h4>
                <div class="comments-list">${commentsHTML || '<p class="no-comments">No comments yet. Share your thoughts!</p>'}</div>
                <div class="comment-input-group">
                    <input type="text" id="comment-input-${post.id}" placeholder="Write a comment..." onkeypress="handleCommentKeyPress(event, ${post.id})">
                    <button class="btn-primary-sm" onclick="submitComment(${post.id})">Post</button>
                </div>
            </div>
        </div>
    `;
}

function safeImageURL(value) {
    const url = String(value || '').trim();
    if (/^\/api\/attachments\/[a-f0-9]{32}\/[A-Za-z0-9._-]+$/.test(url)) return url;
    if (/^\/static\/[A-Za-z0-9._/-]+$/.test(url)) return url;
    if (/^https:\/\//i.test(url)) return url;
    if (/^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=\s]+$/i.test(url)) return url;
    return '';
}

// Hashtag Filtering
function filterByHashtag(tag) {
    currentHashtagFilter = `#${tag}`;
    renderPosts();
}

// Populate Sidebar Hashtags
function renderTrendingHashtags() {
    const trendingContainer = document.getElementById('trending-hashtags');
    if (!trendingContainer) return;

    const hashtagCounts = {};
    allPosts.forEach(post => {
        const matches = (post.content || '').match(/#\w+/g);
        if (matches) {
            matches.forEach(tag => {
                const lower = tag.toLowerCase();
                hashtagCounts[lower] = (hashtagCounts[lower] || 0) + 1;
            });
        }
    });

    const sortedTags = Object.entries(hashtagCounts)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5);

    if (sortedTags.length === 0) {
        trendingContainer.innerHTML = '<p class="text-muted">Post with a #hashtag to see it trending here!</p>';
        return;
    }

    trendingContainer.innerHTML = sortedTags.map(([tag, count]) => `
        <div class="trending-item" onclick="filterByHashtag('${tag.replace('#', '')}')">
            <span class="trending-tag">${tag}</span>
            <span class="trending-count">${count} ${count === 1 ? 'post' : 'posts'}</span>
        </div>
    `).join('');
}

// User Session Status
async function checkUserStatus() {
    try {
        const res = await fetch('/api/status');
        const data = await res.json();
        userRole = data.role || 'guest';
        updateUIForRole();
    } catch (e) {
        console.error('Status check failed:', e);
    }
}

function updateUIForRole() {
    const employeeBadge = document.getElementById('user-role-badge');
    const createPostCard = document.getElementById('create-post-card');
    const authBtn = document.getElementById('auth-btn');

    if (userRole === 'employee') {
        if (employeeBadge) employeeBadge.innerHTML = '<span class="badge employee-badge">Employee</span>';
        if (createPostCard) createPostCard.style.display = 'block';
        if (authBtn) {
            authBtn.textContent = 'Logout';
            authBtn.onclick = logoutUser;
        }
    } else {
        if (employeeBadge) employeeBadge.innerHTML = '<span class="badge guest-badge">Student / Visitor</span>';
        if (createPostCard) createPostCard.style.display = 'none';
        if (authBtn) {
            authBtn.textContent = 'Employee Portal';
            authBtn.onclick = openLoginModal;
        }
    }
    renderPosts();
}

// Form Event Listeners
function setupPostForm() {
    const postForm = document.getElementById('create-post-form');
    if (!postForm) return;

    const attachmentInput = document.getElementById('post-attachment');
    const preview = document.getElementById('attachment-preview');
    const status = document.getElementById('attachment-status');
    const removeAttachment = document.getElementById('remove-attachment');
    let previewURL;
    function clearPreview() {
        if (previewURL) URL.revokeObjectURL(previewURL);
        previewURL = null;
        preview.hidden = true;
        preview.removeAttribute('src');
        status.textContent = '';
        removeAttachment.hidden = true;
    }
    removeAttachment.addEventListener('click', () => {
        attachmentInput.value = '';
        clearPreview();
        status.textContent = 'Attachment removed.';
        attachmentInput.focus();
    });
    attachmentInput.addEventListener('change', () => {
        clearPreview();
        const file = attachmentInput.files[0];
        if (!file) return;
        if (file.size > 3 * 1024 * 1024 || file.size === 0) {
            attachmentInput.value = '';
            status.textContent = 'Choose a nonempty file up to 3 MB.';
            return;
        }
        status.textContent = file.name;
        removeAttachment.hidden = false;
        if (/^image\/(png|jpeg|gif|webp)$/.test(file.type)) {
            previewURL = URL.createObjectURL(file);
            preview.src = previewURL;
            preview.hidden = false;
        }
    });

    postForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const title = document.getElementById('post-title').value.trim();
        const category = document.getElementById('post-category').value;
        const author = document.getElementById('post-author').value.trim() || 'AIIO Administration';
        const content = document.getElementById('post-content').value.trim();

        if (!title || !content) return alert('Please enter both a title and content.');

        const body = new FormData();
        Object.entries({title, category, author, content}).forEach(([key, value]) => body.append(key, value));
        if (attachmentInput.files[0]) body.append('attachment', attachmentInput.files[0]);
        const button = postForm.querySelector('button[type="submit"]');
        button.disabled = true;
        button.textContent = 'Publishing…';

        try {
            const res = await fetch('/api/post', {
                method: 'POST',
                body
            });
            const data = await res.json();

            if (data.success) {
                postForm.reset();
                clearPreview();
                await loadPosts();
            } else {
                alert(data.message || 'Error creating post.');
            }
        } catch (err) {
            alert('Failed to connect to server.');
        } finally {
            button.disabled = false;
            button.textContent = 'Publish Post';
        }
    });
}

async function submitComment(postId) {
    const input = document.getElementById(`comment-input-${postId}`);
    if (!input) return;
    const text = input.value.trim();
    if (!text) return;

    try {
        const res = await fetch(`/api/post/comment/${postId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text })
        });
        const data = await res.json();
        if (data.success) {
            input.value = '';
            await loadPosts();
        } else {
            alert(data.message || 'Error posting comment.');
        }
    } catch (e) {
        alert('Network error posting comment.');
    }
}

function handleCommentKeyPress(event, postId) {
    if (event.key === 'Enter') {
        submitComment(postId);
    }
}

async function deletePost(postId) {
    if (!confirm('Are you sure you want to delete this post?')) return;
    try {
        const res = await fetch(`/api/post/delete/${postId}`, { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            await loadPosts();
        } else {
            alert(data.message || 'Failed to delete post.');
        }
    } catch (e) {
        alert('Error deleting post.');
    }
}

function openLoginModal() {
    const modal = document.getElementById('login-modal');
    if (modal) modal.style.display = 'flex';
}

function closeLoginModal() {
    const modal = document.getElementById('login-modal');
    if (modal) modal.style.display = 'none';
}

function setupLoginForm() {
    const form = document.getElementById('login-form');
    if (!form) return;
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;

        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();

        if (data.success) {
            closeLoginModal();
            userRole = 'employee';
            updateUIForRole();
            await loadPosts();
        } else {
            alert('Invalid credentials.');
        }
    });
}

async function logoutUser() {
    await fetch('/api/logout', { method: 'POST' });
    userRole = 'guest';
    updateUIForRole();
    await loadPosts();
}

function escapeHTML(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
