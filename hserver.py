#!/data/data/com.termux/files/usr/bin/python3
import os
import json
import hashlib
import socket
import shutil
import signal
import humanize
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, render_template_string, request, session, redirect, make_response, send_file, jsonify

# ==================== CONFIGURATION MANAGER ====================
class Config:
    def __init__(self):
        self.base_dir = os.path.expanduser("~/.config/hserver")
        self.file_path = os.path.join(self.base_dir, "config.json")
        self.root = "/sdcard/Documents/.hserver" 
        self.ensure_env()
        self.data = self.load()

    def ensure_env(self):
        os.makedirs(self.base_dir, mode=0o700, exist_ok=True)
        os.makedirs(self.root, mode=0o755, exist_ok=True)

    def hash(self, text): return hashlib.sha256(text.encode()).hexdigest()

    def load(self):
        if not os.path.exists(self.file_path): return self.run_terminal_setup()
        with open(self.file_path, 'r') as f: return json.load(f)

    def run_terminal_setup(self):
        print("\n" + "="*30 + "\n   HS COSMOS SERVER SETUP\n" + "="*30)
        u = input("Username  : ").strip() or "admin"
        p = input("Password  : ").strip() or "admin"
        pt = input("Port      : ").strip() or "9999"
        config = {"user": u, "pass": self.hash(p), "port": int(pt)}
        self.save_data(config)
        return config

    def save_data(self, data):
        with open(self.file_path, 'w') as f: json.dump(data, f, indent=4)

cfg = Config()
app = Flask(__name__)
app.secret_key = "COSMOS_SECURE_" + cfg.data['pass']
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024 * 10 # 10GB Limit

# ==================== HELPERS ====================
def is_auth():
    return session.get('user') == cfg.data['user'] or request.cookies.get('hs_auth') == cfg.data['pass']

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except: return "127.0.0.1"

def get_icon(name, is_dir):
    if is_dir: return "fa-folder", "#fbbf24"
    ext = name.split('.')[-1].lower() if '.' in name else ""
    mapping = {
        'jpg': ('fa-file-image', '#3b82f6'), 'png': ('fa-file-image', '#3b82f6'), 
        'jpeg': ('fa-file-image', '#3b82f6'), 'webp': ('fa-file-image', '#3b82f6'),
        'mp4': ('fa-file-video', '#a855f7'), 'mkv': ('fa-file-video', '#a855f7'),
        'mp3': ('fa-file-audio', '#ec4899'), 'wav': ('fa-file-audio', '#ec4899'),
        'zip': ('fa-file-zipper', '#f59e0b'), '7z': ('fa-file-zipper', '#f59e0b'),
        'py': ('fa-file-code', '#22c55e'), 'pdf': ('fa-file-pdf', '#ef4444'),
        'apk': ('fa-android', '#a3e635'), 'exe': ('fa-windows', '#38bdf8'),
        'txt': ('fa-file-lines', '#94a3b8'), 'json': ('fa-code', '#fbbf24'),
        'html': ('fa-html5', '#f97316'), 'css': ('fa-css3-alt', '#3b82f6'),
        'js': ('fa-js', '#facc15')
    }
    return mapping.get(ext, ('fa-file', '#94a3b8'))

def get_storage_stats():
    stats = {'total': 0, 'img': 0, 'vid': 0, 'aud': 0, 'other': 0, 'count': 0}
    for r, _, files in os.walk(cfg.root):
        for f in files:
            fp = os.path.join(r, f); stats['count'] += 1
            try:
                sz = os.path.getsize(fp); stats['total'] += sz
                ext = f.split('.')[-1].lower()
                if ext in ['jpg', 'png', 'jpeg', 'webp', 'gif']: stats['img'] += sz
                elif ext in ['mp4', 'mkv', 'avi', 'mov']: stats['vid'] += sz
                elif ext in ['mp3', 'wav', 'm4a', 'flac']: stats['aud'] += sz
                else: stats['other'] += sz
            except: continue
    t = stats['total'] if stats['total'] > 0 else 1
    return {
        'total': humanize.naturalsize(stats['total']), 'count': stats['count'],
        'img': humanize.naturalsize(stats['img']), 'p_img': (stats['img']/t)*100,
        'vid': humanize.naturalsize(stats['vid']), 'p_vid': (stats['vid']/t)*100,
        'aud': humanize.naturalsize(stats['aud']), 'p_aud': (stats['aud']/t)*100,
        'other': humanize.naturalsize(stats['other']), 'p_other': (stats['other']/t)*100
    }

# ==================== UI TEMPLATE ====================
UI = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HS Cosmos | Central</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root { --bg: #020617; --card: #0f172a; --border: #1e293b; --blue: #3b82f6; --text: #f8fafc; --dim: #64748b; --danger: #ef4444; --green: #10b981; --yellow: #fbbf24; }
        * { margin:0; padding:0; box-sizing:border-box; font-family: 'Outfit', sans-serif; }
        body { background: var(--bg); color: var(--text); padding-bottom: 30px; }
        .container { width: 95%; max-width: 1000px; margin: auto; }
        .glass { background: rgba(15, 23, 42, 0.7); backdrop-filter: blur(10px); border: 1px solid var(--border); border-radius: 20px; overflow: hidden; margin-top:15px; }
        .nav { display: flex; justify-content: space-between; align-items: center; padding: 20px 0; }
        .btn { padding: 10px 16px; border-radius: 12px; border: 1px solid var(--border); background: var(--card); color: var(--text); cursor: pointer; display: inline-flex; align-items: center; gap: 8px; text-decoration: none; font-size: 14px; transition: 0.2s; }
        .btn:active { transform: scale(0.95); }
        .btn-blue { background: var(--blue); border: none; }
        .btn-danger { background: var(--danger); border: none; color: white;}
        
        .search-bar { width: 100%; padding: 14px 20px; background: var(--card); border: 1px solid var(--border); border-radius: 15px; color: white; margin-bottom: 10px; outline: none; transition: 0.3s; }
        .search-bar:focus { border-color: var(--blue); box-shadow: 0 0 15px rgba(59,130,246,0.2); }
        
        .file-row { display: flex; align-items: center; justify-content: space-between; padding: 12px 15px; border-bottom: 1px solid var(--border); transition: 0.2s; }
        .file-row:hover { background: rgba(255,255,255,0.02); }
        .file-info { display: flex; align-items: center; gap: 15px; text-decoration: none; color: inherit; flex: 1; min-width: 0; cursor: pointer; }
        .fname { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 15px; }
        .fmeta { font-size: 11px; color: var(--dim); }
        
        .thumbnail { width: 45px; height: 45px; border-radius: 10px; object-fit: cover; background: var(--border); display:flex; align-items:center; justify-content:center; }
        
        .modal { display:none; position:fixed; inset:0; background:rgba(0,0,0,0.85); z-index:2000; align-items:center; justify-content:center; padding:20px; backdrop-filter: blur(8px); }
        .modal-content { background:var(--card); border:1px solid var(--border); padding:30px; border-radius:24px; text-align:center; max-width:380px; width:100%; animation: slideUp 0.3s ease; }
        
        @keyframes slideUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }

        .menu-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-top: 20px; }
        .menu-item { background: rgba(255,255,255,0.03); border: 1px solid var(--border); padding: 20px; border-radius: 18px; cursor: pointer; transition: 0.2s; }
        .menu-item:hover { background: rgba(59,130,246,0.1); border-color: var(--blue); }
        .menu-item i { font-size: 2rem; margin-bottom: 10px; display: block; }
        
        #progressWrapper { display:none; position:fixed; bottom:20px; left:50%; transform:translateX(-50%); width:90%; max-width:400px; background:var(--card); border:1px solid var(--border); padding:15px; border-radius:18px; z-index:3000; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }
        #progressBar { width:0%; height:8px; background: var(--blue); border-radius:10px; transition: 0.3s; }

        .pie-box { width: 160px; height: 160px; border-radius: 50%; margin: 20px auto; 
            background: conic-gradient(var(--blue) 0% {{ st.p_img }}%, #a855f7 {{ st.p_img }}% {{ st.p_img + st.p_vid }}%, #ec4899 {{ st.p_img + st.p_vid }}% {{ st.p_img + st.p_vid + st.p_aud }}%, var(--dim) 0% 100%);
        }
        
        textarea#fileEditor { width: 100%; height: 70vh; background: var(--bg); color: #e2e8f0; border: 1px solid var(--border); padding: 15px; border-radius: 12px; font-family: monospace; resize: none; outline: none; }
        video#videoPlayer { width: 100%; max-height: 80vh; border-radius: 12px; }
    </style>
</head>
<body>
    <div class="container">
        {% if page == 'login' %}
        <div class="glass" style="max-width: 380px; margin: 100px auto; padding: 40px; text-align: center;">
            <i class="fa-solid fa-satellite-dish" style="font-size: 3.5rem; color: var(--yellow); margin-bottom: 25px;"></i>
            <h2 style="margin-bottom:25px">Server Login</h2>
            <form method="POST" action="/login">
                <input type="text" name="user" class="btn" style="width:100%; margin-bottom:12px; padding:14px" placeholder="Username" required>
                <input type="password" name="pass" class="btn" style="width:100%; margin-bottom:25px; padding:14px" placeholder="Password" required>
                <button class="btn btn-blue" style="width: 100%; justify-content: center; font-weight:600;"><i class="fa-solid fa-lock-open"></i> LOGIN</button>
            </form>
        </div>
        {% elif page == 'stats' %}
        <div class="nav"><a href="/" class="btn"><i class="fa-solid fa-chevron-left"></i> Back</a><h2><i class="fa-solid fa-chart-line"></i> Cosmos Monitor</h2><div></div></div>
        <div class="glass" style="padding: 40px; text-align: center;">
            <div class="pie-box"></div>
            <h1 style="font-size: 2.2rem; margin-bottom:5px;">{{ st.total }}</h1>
            <p style="color:var(--dim)">Used Space ({{ st.count }} Files)</p>
            <div style="margin-top:30px; display:grid; grid-template-columns: 1fr 1fr; gap:12px; text-align:left;">
                <div class="btn"><i class="fa-solid fa-image" style="color:var(--blue)"></i> Images: {{ st.img }}</div>
                <div class="btn"><i class="fa-solid fa-film" style="color:#a855f7"></i> Videos: {{ st.vid }}</div>
                <div class="btn"><i class="fa-solid fa-music" style="color:#ec4899"></i> Audio: {{ st.aud }}</div>
                <div class="btn"><i class="fa-solid fa-file-contract" style="color:var(--dim)"></i> Other: {{ st.other }}</div>
            </div>
        </div>
        {% else %}
        <div class="nav">
            <h2 style="font-weight:600"><i class="fa-solid fa-satellite-dish" style="color:var(--yellow)"></i> Home<span style="color:var(--blue)">Server</span></h2>
            <div style="display: flex; gap: 8px;">
                <a href="/stats" class="btn" title="Stats"><i class="fa-solid fa-chart-line"></i></a>
                <button onclick="document.getElementById('up').click()" class="btn btn-blue" title="Upload"><i class="fa-solid fa-upload"></i></button>
                <a href="/logout" class="btn" title="Logout"><i class="fa-solid fa-sign-out" style="color:var(--danger)"></i></a>
                <button onclick="openM('shutdownM')" class="btn" style="color:var(--danger)" title="Shutdown"><i class="fa-solid fa-power-off"></i></button>
            </div>
        </div>

        <input type="text" id="search" class="search-bar" placeholder="Search in /{{path}}..." onkeyup="searchFiles()">
        
        <div class="glass">
            <div style="padding: 15px 20px; border-bottom: 1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background: rgba(255,255,255,0.02);">
                <span style="font-size:13px; color:var(--dim)"><i class="fa-solid fa-folder-open"></i> /{{ path }}</span>
                <span onclick="openM('newMenuM')" style="color:var(--green); cursor:pointer; font-size:13px; font-weight:600;"><i class="fa-solid fa-circle-plus"></i> NEW</span>
            </div>
            
            <div id="fileList">
                {% if path != "" %}
                <div class="file-row">
                    <a href="?path={{ parent }}" class="file-info" style="color:var(--blue)"><i class="fa-solid fa-arrow-left"></i> Back</a>
                </div>
                {% endif %}
                
                {% for item in items %}
                <div class="file-row" data-name="{{ item.name.lower() }}">
                    <div class="file-info" onclick="handleFileClick('{{ item.rel }}', {{ 'true' if item.is_img else 'false' }}, {{ 'true' if item.is_dir else 'false' }}, {{ 'true' if item.is_text else 'false' }}, {{ 'true' if item.is_vid else 'false' }})">
                        {% if item.is_img %}
                            <img src="/thumbnail?file={{ item.rel }}" class="thumbnail">
                        {% else %}
                            <div class="thumbnail"><i class="fa-solid {{ item.icon }}" style="color:{{ item.color }}; font-size:1.5rem;"></i></div>
                        {% endif %}
                        <div style="min-width:0; flex:1">
                            <div class="fname">{{ item.name }}</div>
                            {% if not item.is_dir %}<div class="fmeta">{{ item.size }} • {{ item.date }}</div>{% endif %}
                        </div>
                    </div>
                    <div style="display:flex; gap:10px; align-items:center; margin-left:10px;">
                        {% if not item.is_dir %}<a href="/download?file={{ item.rel }}" download style="color:var(--dim)" title="Download"><i class="fa-solid fa-download"></i></a>{% endif %}
                        {% if item.is_text %}<i class="fa-solid fa-edit" onclick="openEditor('{{ item.rel }}')" style="color:var(--blue); cursor:pointer; opacity:0.7" title="Edit"></i>{% endif %}
                        <i class="fa-solid fa-pen" onclick="openRenameModal('{{ item.rel }}', '{{ item.name }}')" style="color:var(--yellow); cursor:pointer; opacity:0.7" title="Rename"></i>
                        <i class="fa-solid fa-trash" onclick="openDeleteModal('{{ item.rel }}', '{{ item.name }}')" style="color:var(--danger); cursor:pointer; opacity:0.7" title="Delete"></i>
                    </div>
                </div>
                {% endfor %}
            </div>
        </div>
        
        <input type="file" id="up" style="display:none" multiple onchange="uploadFiles(this)">
        <div id="progressWrapper">
            <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:8px;"><span><i class="fa-solid fa-cloud-upload"></i> Uploading...</span><span id="pcent">0%</span></div>
            <div style="width:100%; background:var(--border); border-radius:10px;"><div id="progressBar"></div></div>
        </div>
        {% endif %}
    </div>

    <div id="newMenuM" class="modal" onclick="closeM('newMenuM')">
        <div class="modal-content" onclick="event.stopPropagation()">
            <h3 style="margin-bottom:10px">Create New</h3>
            <div class="menu-grid">
                <div class="menu-item" onclick="closeM('newMenuM'); openM('folderM')">
                    <i class="fa-solid fa-folder-plus" style="color:var(--yellow)"></i>
                    <span>Folder</span>
                </div>
                <div class="menu-item" onclick="closeM('newMenuM'); openM('fileM')">
                    <i class="fa-solid fa-file-circle-plus" style="color:var(--blue)"></i>
                    <span>File</span>
                </div>
            </div>
            <button class="btn" style="margin-top:20px; width:100%; justify-content:center" onclick="closeM('newMenuM')">Cancel</button>
        </div>
    </div>

    <div id="editorM" class="modal" style="padding:10px" onclick="closeM('editorM')">
        <div class="glass" style="width:95%; max-width:1200px; padding:20px; text-align:left;" onclick="event.stopPropagation()">
            <div style="display:flex; justify-content:space-between; margin-bottom:15px;">
                <h3 id="editorTitle">Edit File</h3>
                <button class="btn btn-blue" onclick="saveFile()"><i class="fa-solid fa-save"></i> Save</button>
            </div>
            <textarea id="fileEditor" spellcheck="false"></textarea>
            <button class="btn" style="margin-top:10px" onclick="closeM('editorM')">Close</button>
        </div>
    </div>

    <div id="previewM" class="modal" onclick="closeM('previewM')"><img id="previewImg" style="max-width:100%; max-height:85vh; border-radius:12px;"></div>
    <div id="videoM" class="modal" onclick="closeM('videoM')"><video id="videoPlayer" controls></video></div>
    
    <div id="folderM" class="modal"><div class="modal-content"><h3><i class="fa-solid fa-folder-plus"></i> New Folder</h3><input type="text" id="fn" class="search-bar" style="margin:20px 0" placeholder="Folder name..."><br><button class="btn" onclick="closeM('folderM')">Cancel</button> <button class="btn btn-blue" onclick="createF()">Create</button></div></div>
    <div id="fileM" class="modal"><div class="modal-content"><h3><i class="fa-solid fa-file-circle-plus"></i> New File</h3><input type="text" id="fln" class="search-bar" style="margin:20px 0" placeholder="filename.txt..."><br><button class="btn" onclick="closeM('fileM')">Cancel</button> <button class="btn btn-blue" onclick="createFile()">Create</button></div></div>
    <div id="renameM" class="modal"><div class="modal-content"><h3><i class="fa-solid fa-pen"></i> Rename</h3><input type="text" id="rn" class="search-bar" style="margin:20px 0" placeholder="New name..."><br><button class="btn" onclick="closeM('renameM')">Cancel</button> <button id="renameBtn" class="btn btn-blue">Rename</button></div></div>
    <div id="shutdownM" class="modal"><div class="modal-content"><h3><i class="fa-solid fa-power-off"></i> Shutdown?</h3><br><button class="btn" onclick="closeM('shutdownM')">No</button> <button class="btn btn-danger" onclick="fetch('/shutdown').then(()=>location.reload())">Yes</button></div></div>
    <div id="deleteM" class="modal"><div class="modal-content"><h3>Delete?</h3><p id="deleteFileName" style="color:var(--dim); margin:10px 0 20px;"></p><button class="btn" onclick="closeM('deleteM')">Cancel</button> <button id="deleteBtn" class="btn btn-danger">Confirm</button></div></div>

    <script>
        function openM(id) { document.getElementById(id).style.display = 'flex'; }
        function closeM(id) { 
            document.getElementById(id).style.display = 'none'; 
            let vid = document.getElementById('videoPlayer');
            if(vid) { vid.pause(); vid.src = ""; }
        }
        
        let currentEditingFile = "";

        function searchFiles() {
            let q = document.getElementById('search').value.toLowerCase();
            document.querySelectorAll('.file-row[data-name]').forEach(row => {
                row.style.display = row.getAttribute('data-name').includes(q) ? 'flex' : 'none';
            });
        }

        function handleFileClick(rel, isImg, isDir, isText, isVid) {
            if (isDir) { window.location.href = "?path=" + rel; } 
            else if (isImg) { document.getElementById('previewImg').src = "/download?file=" + rel; openM('previewM'); }
            else if (isVid) { document.getElementById('videoPlayer').src = "/download?file=" + rel; openM('videoM'); }
            else if (isText) { openEditor(rel); }
        }

        function openEditor(rel) {
            fetch('/read?file=' + encodeURIComponent(rel))
            .then(res => res.text())
            .then(text => {
                document.getElementById('fileEditor').value = text;
                document.getElementById('editorTitle').innerText = "Editing: " + rel.split('/').pop();
                currentEditingFile = rel;
                openM('editorM');
            });
        }
        
        function saveFile() {
            let content = document.getElementById('fileEditor').value;
            fetch('/save', {
                method: 'POST',
                headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                body: 'file=' + encodeURIComponent(currentEditingFile) + '&content=' + encodeURIComponent(content)
            }).then(() => {
                closeM('editorM');
                alert("File Saved!");
            });
        }

        function uploadFiles(input) {
            let files = input.files; if (files.length === 0) return;
            let formData = new FormData();
            for(let f of files) { formData.append("files", f); }
            let xhr = new XMLHttpRequest();
            xhr.open("POST", "/upload?path={{ path }}", true);
            xhr.upload.onprogress = (e) => {
                if (e.lengthComputable) {
                    let p = Math.round((e.loaded / e.total) * 100);
                    document.getElementById('progressWrapper').style.display = 'block';
                    document.getElementById('progressBar').style.width = p + '%';
                    document.getElementById('pcent').innerText = p + '%';
                }
            };
            xhr.onload = () => location.reload();
            xhr.send(formData);
        }

        function createF() { 
            let n = document.getElementById('fn').value; 
            if(n) fetch('/create_folder?path={{ path }}&name='+encodeURIComponent(n)).then(()=>location.reload()); 
        }

        function createFile() {
            let n = document.getElementById('fln').value;
            if(n) fetch('/create_file?path={{ path }}&name='+encodeURIComponent(n)).then(()=>location.reload());
        }

        function openRenameModal(rel, name) {
            document.getElementById('rn').value = name;
            document.getElementById('renameBtn').onclick = () => {
                let newName = document.getElementById('rn').value;
                if(newName) fetch('/rename?path='+encodeURIComponent(rel)+'&name='+encodeURIComponent(newName)).then(()=>location.reload());
            };
            openM('renameM');
        }

        function openDeleteModal(rel, name) {
            document.getElementById('deleteFileName').innerText = name;
            document.getElementById('deleteBtn').onclick = () => fetch('/delete?path='+encodeURIComponent(rel)).then(()=>location.reload());
            openM('deleteM');
        }
    </script>
</body>
</html>
"""

# ==================== CONTROLLERS ====================
@app.route('/')
def index():
    if not is_auth(): 
        return render_template_string(UI, page='login', st=get_storage_stats())
    
    path_req = request.args.get('path', '').strip('/')
    abs_path = os.path.abspath(os.path.join(cfg.root, path_req))
    
    if not abs_path.startswith(cfg.root) or not os.path.exists(abs_path):
        return redirect('/')
    
    items = []
    try:
        for f in os.listdir(abs_path):
            fp = os.path.join(abs_path, f); is_dir = os.path.isdir(fp)
            dt = datetime.fromtimestamp(os.path.getmtime(fp)).strftime('%d %b, %H:%M')
            icon_cls, icon_col = get_icon(f, is_dir)
            ext = f.split('.')[-1].lower() if '.' in f else ""
            
            # Simple text check
            is_text = False
            if not is_dir:
                try:
                    with open(fp, 'r') as check_f:
                        check_f.read(1024)
                        is_text = True
                except: is_text = False

            items.append({
                "name": f, "is_dir": is_dir, "rel": os.path.join(path_req, f),
                "is_img": ext in ['jpg', 'png', 'jpeg', 'webp', 'gif'],
                "is_vid": ext in ['mp4', 'mkv', 'avi', 'mov'],
                "is_text": is_text,
                "icon": icon_cls, "color": icon_col,
                "size": humanize.naturalsize(os.path.getsize(fp)) if not is_dir else "",
                "date": dt
            })
    except: pass
    
    items.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))
    return render_template_string(UI, page='explorer', items=items, path=path_req, parent=os.path.dirname(path_req), st=get_storage_stats())

@app.route('/login', methods=['POST'])
def login():
    if request.form.get('user') == cfg.data['user'] and cfg.hash(request.form.get('pass')) == cfg.data['pass']:
        session['user'] = cfg.data['user']
        resp = make_response(redirect('/'))
        resp.set_cookie('hs_auth', cfg.data['pass'], max_age=60*60*24*30, httponly=True)
        return resp
    return render_template_string(UI, page='login', st=get_storage_stats())

@app.route('/logout')
def logout():
    resp = make_response(redirect('/'))
    resp.delete_cookie('hs_auth')
    session.clear()
    return resp

@app.route('/stats')
def stats():
    if not is_auth(): return redirect('/')
    return render_template_string(UI, page='stats', st=get_storage_stats())

@app.route('/upload', methods=['POST'])
def upload():
    if not is_auth(): return "Auth Failed", 401
    target_dir = os.path.join(cfg.root, request.args.get('path', '').strip('/'))
    files = request.files.getlist("files")
    for f in files:
        if f.filename:
            f.save(os.path.join(target_dir, secure_filename(f.filename)))
    return "OK"

@app.route('/delete')
def delete():
    if not is_auth(): return "Auth Failed", 401
    p = os.path.join(cfg.root, request.args.get('path', '').strip('/'))
    if os.path.exists(p) and os.path.abspath(p).startswith(cfg.root):
        if os.path.isdir(p): shutil.rmtree(p)
        else: os.remove(p)
    return "OK"

@app.route('/rename')
def rename():
    if not is_auth(): return "Auth Failed", 401
    old_p = os.path.join(cfg.root, request.args.get('path', '').strip('/'))
    new_name = secure_filename(request.args.get('name', ''))
    if not new_name or not os.path.exists(old_p): return "Failed", 400
    
    new_p = os.path.join(os.path.dirname(old_p), new_name)
    os.rename(old_p, new_p)
    return "OK"

@app.route('/create_folder')
def create_folder():
    if not is_auth(): return "Auth Failed", 401
    name = secure_filename(request.args.get('name', 'New Folder'))
    path = os.path.join(cfg.root, request.args.get('path', '').strip('/'), name)
    os.makedirs(path, exist_ok=True)
    return "OK"

@app.route('/create_file')
def create_file():
    if not is_auth(): return "Auth Failed", 401
    name = secure_filename(request.args.get('name', 'newfile.txt'))
    path = os.path.join(cfg.root, request.args.get('path', '').strip('/'), name)
    open(path, 'a').close()
    return "OK"

@app.route('/read')
def read_file():
    if not is_auth(): return "Auth Failed", 401
    p = os.path.join(cfg.root, request.args.get('file', '').strip('/'))
    if os.path.exists(p) and os.path.abspath(p).startswith(cfg.root):
        with open(p, 'r') as f: return f.read()
    return "Failed", 404

@app.route('/save', methods=['POST'])
def save_file():
    if not is_auth(): return "Auth Failed", 401
    p = os.path.join(cfg.root, request.form.get('file', '').strip('/'))
    content = request.form.get('content', '')
    if os.path.exists(p) and os.path.abspath(p).startswith(cfg.root):
        with open(p, 'w') as f: f.write(content)
        return "OK"
    return "Failed", 404

@app.route('/download')
def download():
    if not is_auth(): return "Auth Failed", 401
    p = os.path.join(cfg.root, request.args.get('file', '').strip('/'))
    return send_file(p)

@app.route('/thumbnail')
def thumbnail():
    if not is_auth(): return "Auth Failed", 401
    p = os.path.join(cfg.root, request.args.get('file', '').strip('/'))
    if os.path.exists(p) and os.path.abspath(p).startswith(cfg.root):
        return send_file(p)
    return "", 404

@app.route('/shutdown')
def shutdown():
    if not is_auth(): return "Auth Failed", 401
    os.kill(os.getpid(), signal.SIGINT)
    return "Done"

if __name__ == '__main__':
    print(f"Server is running: http://{get_ip()}:{cfg.data['port']}")
    app.run(host='0.0.0.0', port=cfg.data['port'])
