/* ===== Mini Drive — Frontend App ===== */
const API = '/api/v1';
let accessToken = localStorage.getItem('access_token');
let currentFolder = null; // null = root
let currentView = 'drive';
let folderStack = []; // breadcrumb history

// ===== UTILITIES =====
function formatSize(bytes) {
    if (!bytes) return '0 B';
    const units = ['B','KB','MB','GB','TB'];
    let i = 0;
    while (bytes >= 1024 && i < units.length - 1) { bytes /= 1024; i++; }
    return bytes.toFixed(bytes < 10 && i > 0 ? 1 : 0) + ' ' + units[i];
}
function timeAgo(dateStr) {
    const diff = (Date.now() - new Date(dateStr).getTime()) / 1000;
    if (diff < 60) return 'just now';
    if (diff < 3600) return Math.floor(diff/60) + 'm ago';
    if (diff < 86400) return Math.floor(diff/3600) + 'h ago';
    return Math.floor(diff/86400) + 'd ago';
}
function fileIcon(mime) {
    if (!mime) return 'insert_drive_file';
    if (mime.startsWith('image/')) return 'image';
    if (mime.startsWith('video/')) return 'movie';
    if (mime.startsWith('audio/')) return 'audiotrack';
    if (mime.includes('pdf')) return 'picture_as_pdf';
    if (mime.includes('zip') || mime.includes('rar')) return 'folder_zip';
    if (mime.includes('sheet') || mime.includes('csv')) return 'table_chart';
    if (mime.includes('document') || mime.includes('word')) return 'description';
    if (mime.includes('text')) return 'article';
    return 'insert_drive_file';
}

// ===== API HELPER =====
async function api(path, options = {}) {
    const headers = options.headers || {};
    if (accessToken) headers['Authorization'] = 'Bearer ' + accessToken;
    if (!(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
    const res = await fetch(API + path, { ...options, headers });
    if (res.status === 401) { logout(); return null; }
    if (res.status === 204) return {};
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || data.detail || JSON.stringify(data));
    return data;
}

// ===== TOAST =====
function toast(message, type = 'info') {
    const el = document.createElement('div');
    el.className = 'toast toast-' + type;
    el.textContent = message;
    document.getElementById('toast-container').appendChild(el);
    setTimeout(() => el.remove(), 3000);
}

// ===== MODAL =====
function openModal(title, bodyHTML, footerHTML = '') {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-body').innerHTML = bodyHTML;
    document.getElementById('modal-footer').innerHTML = footerHTML;
    document.getElementById('modal-overlay').style.display = 'flex';
}
function closeModal() {
    document.getElementById('modal-overlay').style.display = 'none';
    document.getElementById('modal-box').style.maxWidth = '440px';
}

// ===== AUTH =====
document.querySelectorAll('.auth-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        const isLogin = tab.dataset.tab === 'login';
        document.getElementById('login-form').style.display = isLogin ? 'block' : 'none';
        document.getElementById('register-form').style.display = isLogin ? 'none' : 'block';
        document.getElementById('auth-error').style.display = 'none';
    });
});
function showAuthError(msg) {
    const el = document.getElementById('auth-error');
    el.textContent = msg; el.style.display = 'block';
}
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
        const data = await fetch(API + '/auth/login/', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                email: document.getElementById('login-email').value,
                password: document.getElementById('login-password').value
            })
        }).then(r => r.json());
        if (data.access) {
            accessToken = data.access;
            localStorage.setItem('access_token', data.access);
            localStorage.setItem('refresh_token', data.refresh);
            showApp();
        } else {
            showAuthError(data.detail || 'Invalid credentials');
        }
    } catch (err) { showAuthError('Login failed'); }
});
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
        const res = await fetch(API + '/auth/register/', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                username: document.getElementById('reg-username').value,
                email: document.getElementById('reg-email').value,
                password: document.getElementById('reg-password').value
            })
        });
        const data = await res.json();
        if (res.ok) {
            toast('Account created! Please sign in.', 'success');
            document.querySelector('.auth-tab[data-tab="login"]').click();
        } else {
            const msg = typeof data === 'object' ? Object.values(data).flat().join(' ') : data;
            showAuthError(msg);
        }
    } catch (err) { showAuthError('Registration failed'); }
});
function logout() {
    accessToken = null;
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    document.getElementById('app').style.display = 'none';
    document.getElementById('auth-screen').style.display = 'flex';
}
document.getElementById('btn-logout').addEventListener('click', logout);

// ===== APP INIT =====
async function showApp() {
    document.getElementById('auth-screen').style.display = 'none';
    document.getElementById('app').style.display = 'flex';
    await loadProfile();
    navigateTo('drive');
}

// ===== PROFILE =====
async function loadProfile() {
    try {
        const user = await api('/auth/profile/');
        if (!user) return;
        document.getElementById('profile-name').textContent = user.username;
        document.getElementById('profile-email').textContent = user.email;
        document.getElementById('profile-avatar').textContent = (user.username || 'U')[0].toUpperCase();
        const pct = user.quota_usage_percent || 0;
        document.getElementById('storage-fill').style.width = pct + '%';
        document.getElementById('storage-text').textContent = formatSize(user.used_bytes) + ' / ' + formatSize(user.quota_bytes);
    } catch (e) { console.error('Profile error', e); }
}

// ===== NAVIGATION =====
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        navigateTo(item.dataset.view);
    });
});
function navigateTo(view) {
    currentView = view;
    document.querySelectorAll('.nav-item').forEach(n => n.classList.toggle('active', n.dataset.view === view));
    currentFolder = null;
    folderStack = [];
    updateBreadcrumb();
    if (view === 'drive') loadDrive();
    else if (view === 'starred') loadStarred();
    else if (view === 'trash') loadTrash();
    else if (view === 'shared') loadShared();
    else if (view === 'activity') loadActivity();
}

// ===== BREADCRUMB =====
function updateBreadcrumb() {
    const bc = document.getElementById('breadcrumb');
    const labels = { drive: 'My Drive', starred: 'Starred', trash: 'Trash', shared: 'Shared Links', activity: 'Activity' };
    let html = `<span class="breadcrumb-item" onclick="navigateTo('${currentView}')">${labels[currentView]}</span>`;
    folderStack.forEach(f => {
        html += `<span class="breadcrumb-sep material-icons-round">chevron_right</span>`;
        html += `<span class="breadcrumb-item" onclick="openFolder('${f.id}','${f.name}')">${f.name}</span>`;
    });
    bc.innerHTML = html;
}

// ===== LOAD DRIVE (folders + files) =====
async function loadDrive() {
    showLoading(true);
    try {
        const params = currentFolder ? '?parent=' + currentFolder : '';
        const data = await api('/folders/' + params);
        renderGrid(data.folders || [], data.files || []);
    } catch (e) { toast(e.message, 'error'); }
    showLoading(false);
}

function openFolder(id, name) {
    // If already in stack, pop back to it
    const idx = folderStack.findIndex(f => f.id === id);
    if (idx >= 0) folderStack = folderStack.slice(0, idx + 1);
    else folderStack.push({ id, name });
    currentFolder = id;
    updateBreadcrumb();
    loadDrive();
}

// ===== LOAD STARRED =====
async function loadStarred() {
    showLoading(true);
    try {
        const files = await api('/storage/starred/');
        renderGrid([], files || []);
    } catch (e) { toast(e.message, 'error'); }
    showLoading(false);
}

// ===== LOAD TRASH =====
async function loadTrash() {
    showLoading(true);
    try {
        const files = await api('/storage/trash/');
        renderTrash(files || []);
    } catch (e) { toast(e.message, 'error'); }
    showLoading(false);
}

// ===== LOAD SHARED =====
async function loadShared() {
    showLoading(true);
    try {
        const shares = await api('/sharing/');
        renderShared(shares || []);
    } catch (e) { toast(e.message, 'error'); }
    showLoading(false);
}

// ===== LOAD ACTIVITY =====
async function loadActivity() {
    showLoading(true);
    try {
        const logs = await api('/activity/');
        renderActivity(logs || []);
    } catch (e) { toast(e.message, 'error'); }
    showLoading(false);
}

// ===== RENDER GRID =====
function renderGrid(folders, files) {
    const fGrid = document.getElementById('folders-grid');
    const fiGrid = document.getElementById('files-grid');
    const fTitle = document.getElementById('folders-title');
    const fiTitle = document.getElementById('files-title');
    const empty = document.getElementById('empty-state');

    fTitle.style.display = folders.length ? 'block' : 'none';
    fiTitle.style.display = files.length ? 'block' : 'none';
    empty.style.display = (!folders.length && !files.length) ? 'flex' : 'none';

    fGrid.innerHTML = folders.map(f => `
        <div class="item-card" ondblclick="openFolder('${f.id}','${f.name}')">
            <div class="card-actions">
                <button class="btn-icon ${f.is_starred ? 'star-active' : ''}" onclick="event.stopPropagation();starFolder('${f.id}')" title="Star">
                    <span class="material-icons-round">${f.is_starred ? 'star' : 'star_border'}</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();renameFolder('${f.id}','${f.name}')" title="Rename">
                    <span class="material-icons-round">edit</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();deleteFolder('${f.id}','${f.name}')" title="Delete">
                    <span class="material-icons-round">delete</span>
                </button>
            </div>
            <span class="material-icons-round card-icon folder-icon">folder</span>
            <div class="card-name" title="${f.name}">${f.name}</div>
            <div class="card-meta">${f.children_count || 0} folders · ${f.files_count || 0} files</div>
        </div>
    `).join('');

    fiGrid.innerHTML = files.map(f => {
        const eName = (f.name||"").replace(/'/g, "\\'");
        return `
        <div class="item-card" onclick="previewFile('${f.id}','${eName}','${f.mime_type||''}')">
            <div class="card-actions">
                <button class="btn-icon ${f.is_starred ? 'star-active' : ''}" onclick="event.stopPropagation();starFile('${f.id}')" title="Star">
                    <span class="material-icons-round">${f.is_starred ? 'star' : 'star_border'}</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();downloadFile('${f.id}')" title="Download">
                    <span class="material-icons-round">download</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();shareFile('${f.id}','${eName}')" title="Share">
                    <span class="material-icons-round">link</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();renameFile('${f.id}','${eName}')" title="Rename">
                    <span class="material-icons-round">edit</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();deleteFile('${f.id}','${eName}')" title="Delete">
                    <span class="material-icons-round">delete</span>
                </button>
            </div>
            <span class="material-icons-round card-icon file-icon">${fileIcon(f.mime_type)}</span>
            <div class="card-name" title="${f.name}">${f.name}</div>
            <div class="card-meta">${formatSize(f.size)} · ${timeAgo(f.created_at)}</div>
        </div>
    `;
    }).join('');
}

function renderTrash(files) {
    const fGrid = document.getElementById('folders-grid');
    const fiGrid = document.getElementById('files-grid');
    document.getElementById('folders-title').style.display = 'none';
    document.getElementById('files-title').style.display = files.length ? 'block' : 'none';
    document.getElementById('files-title').textContent = 'Trash';
    document.getElementById('empty-state').style.display = files.length ? 'none' : 'flex';
    fGrid.innerHTML = '';
    fiGrid.innerHTML = files.map(f => `
        <div class="item-card">
            <div class="card-actions">
                <button class="btn-icon" onclick="event.stopPropagation();restoreFile('${f.id}')" title="Restore">
                    <span class="material-icons-round">restore</span>
                </button>
                <button class="btn-icon" onclick="event.stopPropagation();permDeleteFile('${f.id}','${f.name}')" title="Delete forever">
                    <span class="material-icons-round">delete_forever</span>
                </button>
            </div>
            <span class="material-icons-round card-icon file-icon">${fileIcon(f.mime_type)}</span>
            <div class="card-name" title="${f.name}">${f.name}</div>
            <div class="card-meta">${formatSize(f.size)} · deleted ${timeAgo(f.deleted_at)}</div>
        </div>
    `).join('');
}

function renderShared(shares) {
    const fGrid = document.getElementById('folders-grid');
    const fiGrid = document.getElementById('files-grid');
    document.getElementById('folders-title').style.display = 'none';
    document.getElementById('files-title').style.display = shares.length ? 'block' : 'none';
    document.getElementById('files-title').textContent = 'Shared Links';
    document.getElementById('empty-state').style.display = shares.length ? 'none' : 'flex';
    fGrid.innerHTML = '';
    fiGrid.innerHTML = '';
    const container = document.getElementById('files-grid');
    container.style.display = 'block';
    container.innerHTML = shares.map(s => `
        <div class="share-item">
            <span class="material-icons-round" style="color:var(--accent)">${s.file_name ? 'insert_drive_file' : 'folder'}</span>
            <div class="share-info">
                <div class="share-name">${s.file_name || s.folder_name || 'Unknown'}</div>
                <div class="share-meta">${s.permission} · ${s.is_expired ? 'Expired' : 'Active'} · ${timeAgo(s.created_at)}</div>
            </div>
            <button class="btn-icon" onclick="copyShareLink('${s.token}')" title="Copy link"><span class="material-icons-round">content_copy</span></button>
            <button class="btn-icon" onclick="revokeShare('${s.id}')" title="Revoke"><span class="material-icons-round">link_off</span></button>
        </div>
    `).join('');
}

function renderActivity(logs) {
    const fGrid = document.getElementById('folders-grid');
    const fiGrid = document.getElementById('files-grid');
    document.getElementById('folders-title').style.display = 'none';
    document.getElementById('files-title').style.display = logs.length ? 'block' : 'none';
    document.getElementById('files-title').textContent = 'Recent Activity';
    document.getElementById('empty-state').style.display = logs.length ? 'none' : 'flex';
    fGrid.innerHTML = '';
    const actionIcons = { FILE_UPLOADED:'cloud_upload', FILE_DOWNLOADED:'download', FILE_DELETED:'delete', FILE_RESTORED:'restore', FILE_STARRED:'star', FILE_RENAMED:'edit', FOLDER_CREATED:'create_new_folder', SHARE_CREATED:'link' };
    fiGrid.innerHTML = '';
    fiGrid.style.display = 'block';
    fiGrid.innerHTML = logs.map(l => `
        <div class="activity-item">
            <span class="material-icons-round">${actionIcons[l.action] || 'info'}</span>
            <span class="activity-text"><strong>${l.action.replace(/_/g,' ')}</strong> — ${l.target_name || l.target_id}</span>
            <span class="activity-time">${timeAgo(l.timestamp)}</span>
        </div>
    `).join('');
}

function showLoading(show) {
    document.getElementById('loading').style.display = show ? 'flex' : 'none';
    document.getElementById('content-area').style.display = show ? 'none' : 'block';
}

// ===== FILE OPERATIONS =====
async function uploadFiles(fileList) {
    for (const file of fileList) {
        const form = new FormData();
        form.append('file', file);
        if (currentFolder) form.append('folder', currentFolder);
        try {
            await api('/storage/upload/', { method: 'POST', body: form });
            toast(`Uploaded: ${file.name}`, 'success');
        } catch (e) { toast(`Failed: ${file.name} — ${e.message}`, 'error'); }
    }
    loadProfile();
    if (currentView === 'drive') loadDrive();
}
// Fetch file as blob with auth
async function fetchFileBlob(id) {
    const url = API + '/storage/files/' + id + '/download/';
    const res = await fetch(url, { headers: { 'Authorization': 'Bearer ' + accessToken } });
    if (!res.ok) throw new Error('Failed to fetch file');
    const blob = await res.blob();
    const disp = res.headers.get('content-disposition') || '';
    const match = disp.match(/filename="(.+)"/);
    const filename = match ? match[1] : 'download';
    return { blob, filename };
}

async function downloadFile(id) {
    try {
        const { blob, filename } = await fetchFileBlob(id);
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
        toast('Download started', 'success');
    } catch (e) { toast('Download failed', 'error'); }
}

// ===== FILE PREVIEW =====
async function previewFile(id, name, mime) {
    const previewable = mime && (
        mime.startsWith('image/') ||
        mime.startsWith('video/') ||
        mime.startsWith('audio/') ||
        mime === 'application/pdf' ||
        mime.startsWith('text/')
    );
    if (!previewable) {
        // Not previewable — just download
        downloadFile(id);
        return;
    }
    try {
        const { blob } = await fetchFileBlob(id);
        const blobUrl = URL.createObjectURL(blob);
        let content = '';
        if (mime.startsWith('image/')) {
            content = `<img src="${blobUrl}" style="max-width:100%;max-height:70vh;border-radius:8px;">`;
        } else if (mime.startsWith('video/')) {
            content = `<video src="${blobUrl}" controls autoplay style="max-width:100%;max-height:70vh;border-radius:8px;"></video>`;
        } else if (mime.startsWith('audio/')) {
            content = `<audio src="${blobUrl}" controls autoplay style="width:100%;"></audio>`;
        } else if (mime === 'application/pdf') {
            content = `<iframe src="${blobUrl}" style="width:100%;height:70vh;border:none;border-radius:8px;"></iframe>`;
        } else if (mime.startsWith('text/')) {
            const text = await blob.text();
            const escaped = text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
            content = `<pre style="max-height:70vh;overflow:auto;padding:16px;background:var(--bg-input);border-radius:8px;font-size:13px;white-space:pre-wrap;word-break:break-word;">${escaped}</pre>`;
        }
        openModal(name, content,
            `<button class="btn-secondary" onclick="closeModal()">Close</button>
             <button class="btn-primary btn-sm" onclick="downloadFile('${id}')">Download</button>`);
        // Expand modal for previews
        document.getElementById('modal-box').style.maxWidth = '720px';
    } catch (e) {
        toast('Could not open file: ' + e.message, 'error');
    }
}
async function deleteFile(id, name) {
    openModal('Move to Trash', `<p class="modal-info">Move <strong>${name}</strong> to trash?</p>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-danger" onclick="doDeleteFile('${id}')">Move to Trash</button>`);
}
async function doDeleteFile(id) {
    try { await api('/storage/files/' + id + '/', { method: 'DELETE' }); toast('Moved to trash', 'success'); closeModal(); loadDrive(); loadProfile(); }
    catch (e) { toast(e.message, 'error'); }
}
async function restoreFile(id) {
    try { await api('/storage/trash/' + id + '/restore/', { method: 'POST' }); toast('Restored', 'success'); loadTrash(); loadProfile(); }
    catch (e) { toast(e.message, 'error'); }
}
async function permDeleteFile(id, name) {
    openModal('Delete Forever', `<p class="modal-info">Permanently delete <strong>${name}</strong>? This cannot be undone.</p>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-danger" onclick="doPermDelete('${id}')">Delete Forever</button>`);
}
async function doPermDelete(id) {
    try { await api('/storage/trash/' + id + '/', { method: 'DELETE' }); toast('Permanently deleted', 'success'); closeModal(); loadTrash(); loadProfile(); }
    catch (e) { toast(e.message, 'error'); }
}
async function renameFile(id, oldName) {
    openModal('Rename File', `<input type="text" id="rename-input" value="${oldName}" autofocus>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-primary btn-sm" onclick="doRenameFile('${id}')">Rename</button>`);
    setTimeout(() => { const inp = document.getElementById('rename-input'); inp.focus(); inp.select(); }, 100);
}
async function doRenameFile(id) {
    const name = document.getElementById('rename-input').value.trim();
    if (!name) return;
    try { await api('/storage/files/' + id + '/', { method: 'PATCH', body: JSON.stringify({ name }) }); toast('Renamed', 'success'); closeModal(); loadDrive(); }
    catch (e) { toast(e.message, 'error'); }
}
async function starFile(id) {
    try { await api('/storage/files/' + id + '/star/', { method: 'POST' }); if (currentView === 'drive') loadDrive(); else loadStarred(); }
    catch (e) { toast(e.message, 'error'); }
}
async function shareFile(id, name) {
    try {
        const share = await api('/sharing/file/', { method: 'POST', body: JSON.stringify({ file_id: id }) });
        const url = window.location.origin + API + '/sharing/access/' + share.token + '/';
        openModal('Share Link Created', `<p class="modal-info">Share link for <strong>${name}</strong>:</p><div class="share-token">${url}</div>`,
            `<button class="btn-primary btn-sm" onclick="navigator.clipboard.writeText('${url}');toast('Copied!','success');closeModal()">Copy Link</button>`);
    } catch (e) { toast(e.message, 'error'); }
}
function copyShareLink(token) {
    const url = window.location.origin + API + '/sharing/access/' + token + '/';
    navigator.clipboard.writeText(url);
    toast('Link copied!', 'success');
}
async function revokeShare(id) {
    try { await api('/sharing/' + id + '/', { method: 'DELETE' }); toast('Share revoked', 'success'); loadShared(); }
    catch (e) { toast(e.message, 'error'); }
}

// ===== FOLDER OPERATIONS =====
document.getElementById('btn-new-folder').addEventListener('click', () => {
    openModal('New Folder', `<input type="text" id="folder-name-input" placeholder="Folder name" autofocus>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-primary btn-sm" onclick="doCreateFolder()">Create</button>`);
    setTimeout(() => document.getElementById('folder-name-input')?.focus(), 100);
});
async function doCreateFolder() {
    const name = document.getElementById('folder-name-input').value.trim();
    if (!name) return;
    try {
        const body = { name };
        if (currentFolder) body.parent = currentFolder;
        await api('/folders/', { method: 'POST', body: JSON.stringify(body) });
        toast('Folder created', 'success'); closeModal(); loadDrive();
    } catch (e) { toast(e.message, 'error'); }
}
async function renameFolder(id, oldName) {
    openModal('Rename Folder', `<input type="text" id="rename-input" value="${oldName}" autofocus>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-primary btn-sm" onclick="doRenameFolder('${id}')">Rename</button>`);
    setTimeout(() => { const inp = document.getElementById('rename-input'); inp.focus(); inp.select(); }, 100);
}
async function doRenameFolder(id) {
    const name = document.getElementById('rename-input').value.trim();
    if (!name) return;
    try { await api('/folders/' + id + '/', { method: 'PATCH', body: JSON.stringify({ name }) }); toast('Renamed', 'success'); closeModal(); loadDrive(); }
    catch (e) { toast(e.message, 'error'); }
}
async function deleteFolder(id, name) {
    openModal('Delete Folder', `<p class="modal-info">Delete <strong>${name}</strong> and all its contents?</p>`,
        `<button class="btn-secondary" onclick="closeModal()">Cancel</button>
         <button class="btn-danger" onclick="doDeleteFolder('${id}')">Delete</button>`);
}
async function doDeleteFolder(id) {
    try { await api('/folders/' + id + '/', { method: 'DELETE' }); toast('Folder deleted', 'success'); closeModal(); loadDrive(); }
    catch (e) { toast(e.message, 'error'); }
}
async function starFolder(id) {
    try { await api('/folders/' + id + '/star/', { method: 'POST' }); loadDrive(); }
    catch (e) { toast(e.message, 'error'); }
}

// ===== UPLOAD BUTTON & DRAG-DROP =====
document.getElementById('btn-upload').addEventListener('click', () => document.getElementById('file-input').click());
document.getElementById('file-input').addEventListener('change', (e) => { if (e.target.files.length) uploadFiles(e.target.files); e.target.value = ''; });

['dragenter','dragover'].forEach(evt => {
    document.addEventListener(evt, (e) => { e.preventDefault(); document.getElementById('drop-zone').style.display = 'flex'; });
});
['dragleave','drop'].forEach(evt => {
    document.addEventListener(evt, (e) => { e.preventDefault(); document.getElementById('drop-zone').style.display = 'none'; });
});
document.addEventListener('drop', (e) => { e.preventDefault(); if (e.dataTransfer.files.length && accessToken) uploadFiles(e.dataTransfer.files); });

// ===== SEARCH =====
let searchTimeout;
document.getElementById('search-input').addEventListener('input', (e) => {
    clearTimeout(searchTimeout);
    const q = e.target.value.trim();
    if (!q) { if (currentView === 'drive') loadDrive(); return; }
    searchTimeout = setTimeout(async () => {
        try {
            const files = await api('/storage/files/?search=' + encodeURIComponent(q));
            renderGrid([], files || []);
        } catch (e) { toast(e.message, 'error'); }
    }, 300);
});

// ===== MODAL CLOSE =====
document.getElementById('modal-close').addEventListener('click', closeModal);
document.getElementById('modal-overlay').addEventListener('click', (e) => { if (e.target === e.currentTarget) closeModal(); });

// ===== BOOTSTRAP =====
if (accessToken) showApp();
