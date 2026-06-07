from flask import Flask, request, redirect, send_file, render_template_string
import random
import string
import qrcode
from io import BytesIO
import time
from datetime import datetime
import base64
import json

app = Flask(__name__)

# ============ STORAGE ============
urls = {}  # code -> {'url': url, 'expires_at': timestamp, 'created_at': timestamp}
clicks = {}  # code -> click count

# ============ HELPERS ============
def make_short_code():
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(6))

def generate_qr(url):
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#667eea", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer

# ============ BEAUTIFUL UI (Same style as banking dashboard) ============
HOME_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Shortly - Modern URL Shortener</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0e2a;
            color: #fff;
            min-height: 100vh;
        }

        /* Dashboard Layout */
        .dashboard {
            display: flex;
            min-height: 100vh;
        }

        /* Sidebar */
        .sidebar {
            width: 280px;
            background: rgba(18, 22, 55, 0.95);
            backdrop-filter: blur(10px);
            padding: 30px 20px;
            border-right: 1px solid rgba(255,255,255,0.1);
            position: fixed;
            height: 100vh;
            overflow-y: auto;
        }

        .logo {
            font-size: 28px;
            font-weight: bold;
            margin-bottom: 40px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .nav-item {
            display: flex;
            align-items: center;
            padding: 12px 20px;
            margin: 8px 0;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s;
            color: #a0a4c0;
        }

        .nav-item:hover, .nav-item.active {
            background: rgba(102, 126, 234, 0.2);
            color: white;
        }

        .nav-item .icon {
            margin-right: 12px;
            font-size: 20px;
        }

        /* Main Content */
        .main-content {
            flex: 1;
            margin-left: 280px;
            padding: 30px 40px;
        }

        /* Top Bar */
        .top-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
        }

        .search-bar {
            background: rgba(255,255,255,0.1);
            padding: 10px 20px;
            border-radius: 25px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .search-bar input {
            background: none;
            border: none;
            color: white;
            outline: none;
        }

        .user-info {
            display: flex;
            align-items: center;
            gap: 15px;
        }

        .avatar {
            width: 45px;
            height: 45px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
        }

        /* Stats Cards */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .stat-card {
            background: rgba(255,255,255,0.08);
            backdrop-filter: blur(10px);
            border-radius: 20px;
            padding: 20px;
            border: 1px solid rgba(255,255,255,0.1);
        }

        .stat-card .label {
            color: #a0a4c0;
            font-size: 14px;
            margin-bottom: 8px;
        }

        .stat-card .value {
            font-size: 32px;
            font-weight: bold;
            margin-bottom: 10px;
        }

        /* Main Card */
        .main-card {
            background: linear-gradient(135deg, #667eea, #764ba2);
            border-radius: 30px;
            padding: 30px;
            margin-bottom: 30px;
            position: relative;
            overflow: hidden;
        }

        .main-card::before {
            content: '';
            position: absolute;
            top: -50%;
            right: -50%;
            width: 200%;
            height: 200%;
            background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
            pointer-events: none;
        }

        .main-card h2 {
            margin-bottom: 20px;
        }

        /* Form */
        .form-group {
            margin-bottom: 15px;
        }

        .form-group input, .form-group select {
            width: 100%;
            padding: 14px 18px;
            background: rgba(255,255,255,0.2);
            border: 1px solid rgba(255,255,255,0.3);
            border-radius: 16px;
            color: white;
            font-size: 16px;
        }

        .form-group input::placeholder {
            color: rgba(255,255,255,0.7);
        }

        .form-group input:focus, .form-group select:focus {
            outline: none;
            background: rgba(255,255,255,0.3);
        }

        button {
            width: 100%;
            padding: 14px;
            background: white;
            border: none;
            border-radius: 16px;
            color: #667eea;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: all 0.3s;
        }

        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(0,0,0,0.2);
        }

        /* Result Card */
        .result-card {
            background: rgba(255,255,255,0.08);
            border-radius: 20px;
            padding: 20px;
            margin-top: 20px;
            display: none;
        }

        /* Transactions/URLs Table */
        .urls-card {
            background: rgba(255,255,255,0.08);
            border-radius: 20px;
            padding: 20px;
            margin-top: 30px;
        }

        .urls-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            flex-wrap: wrap;
            gap: 15px;
        }

        .tabs {
            display: flex;
            gap: 10px;
        }

        .tab {
            padding: 8px 20px;
            border-radius: 20px;
            cursor: pointer;
            background: rgba(255,255,255,0.05);
        }

        .tab.active {
            background: #667eea;
        }

        .url-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 0;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }

        .url-left {
            display: flex;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
        }

        .url-code {
            background: rgba(102,126,234,0.3);
            padding: 5px 12px;
            border-radius: 12px;
            font-family: monospace;
        }

        .url-dest {
            color: #a0a4c0;
            font-size: 14px;
            max-width: 300px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }

        .url-clicks {
            font-size: 14px;
            color: #4caf50;
        }

        .qr-btn, .copy-btn {
            background: none;
            border: none;
            color: #667eea;
            cursor: pointer;
            padding: 5px 10px;
            border-radius: 8px;
            width: auto;
            display: inline-block;
        }

        .qr-btn:hover, .copy-btn:hover {
            background: rgba(102,126,234,0.2);
            transform: none;
        }

        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.8);
            justify-content: center;
            align-items: center;
            z-index: 1000;
        }

        .modal-content {
            background: #1a1e3a;
            border-radius: 20px;
            padding: 30px;
            width: 90%;
            max-width: 400px;
            text-align: center;
        }

        .modal-content img {
            margin: 20px 0;
        }

        .close {
            float: right;
            cursor: pointer;
            font-size: 24px;
        }
    </style>
</head>
<body>
    <div class="dashboard">
        <!-- Sidebar -->
        <div class="sidebar">
            <div class="logo">Shortly</div>
            <div class="nav-menu">
                <div class="nav-item active">
                    <span class="icon">🔗</span>
                    <span>Dashboard</span>
                </div>
                <div class="nav-item" onclick="location.href='/stats'">
                    <span class="icon">📊</span>
                    <span>Analytics</span>
                </div>
                <div class="nav-item" onclick="location.href='/'">
                    <span class="icon">✨</span>
                    <span>Shorten</span>
                </div>
            </div>
        </div>

        <!-- Main Content -->
        <div class="main-content">
            <!-- Top Bar -->
            <div class="top-bar">
                <div class="search-bar">
                    <span>🔍</span>
                    <input type="text" id="searchInput" placeholder="Search your URLs..." onkeyup="searchUrls()">
                </div>
                <div class="user-info">
                    <span>URL Shortener</span>
                    <div class="avatar">US</div>
                </div>
            </div>

            <!-- Stats Grid -->
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="label">Total URLs</div>
                    <div class="value" id="totalUrls">0</div>
                </div>
                <div class="stat-card">
                    <div class="label">Total Clicks</div>
                    <div class="value" id="totalClicks">0</div>
                </div>
                <div class="stat-card">
                    <div class="label">Active Links</div>
                    <div class="value" id="activeUrls">0</div>
                </div>
            </div>

            <!-- Main Card - URL Shortener Form -->
            <div class="main-card">
                <h2>✨ Shorten a URL</h2>
                <form id="shortenForm">
                    <div class="form-group">
                        <input type="text" id="longUrl" placeholder="https://example.com/very/long/url" required>
                    </div>
                    <div class="form-group">
                        <input type="text" id="customCode" placeholder="Custom code (optional)">
                    </div>
                    <div class="form-group">
                        <select id="expiryDays">
                            <option value="7">Expires in 7 days</option>
                            <option value="30">Expires in 30 days</option>
                            <option value="90">Expires in 90 days</option>
                            <option value="365">Expires in 1 year</option>
                        </select>
                    </div>
                    <button type="submit">🚀 Shorten URL</button>
                </form>

                <!-- Result Card -->
                <div id="resultCard" class="result-card">
                    <div id="resultContent"></div>
                </div>
            </div>

            <!-- URLs List -->
            <div class="urls-card">
                <div class="urls-header">
                    <h3>📋 Your URLs</h3>
                    <div class="tabs">
                        <div class="tab active" onclick="filterUrls('all')">All</div>
                        <div class="tab" onclick="filterUrls('active')">Active</div>
                        <div class="tab" onclick="filterUrls('expired')">Expired</div>
                    </div>
                </div>
                <div id="urlsList"></div>
            </div>
        </div>
    </div>

    <!-- QR Modal -->
    <div id="qrModal" class="modal">
        <div class="modal-content">
            <span class="close" onclick="closeQrModal()">&times;</span>
            <h3>📱 QR Code</h3>
            <img id="qrImage" src="" style="max-width: 200px;">
            <p id="qrUrl"></p>
        </div>
    </div>

    <script>
        let allUrls = [];

        async function loadStats() {
            const response = await fetch('/api/stats');
            const data = await response.json();
            document.getElementById('totalUrls').innerText = data.total_urls;
            document.getElementById('totalClicks').innerText = data.total_clicks;
            document.getElementById('activeUrls').innerText = data.active_urls;
        }

        async function loadUrls() {
            const response = await fetch('/api/urls');
            allUrls = await response.json();
            renderUrls();
        }

        let currentFilter = 'all';

        function renderUrls() {
            let filtered = allUrls;
            if (currentFilter === 'active') {
                filtered = allUrls.filter(u => !u.expired);
            } else if (currentFilter === 'expired') {
                filtered = allUrls.filter(u => u.expired);
            }

            const container = document.getElementById('urlsList');
            if (filtered.length === 0) {
                container.innerHTML = '<div style="text-align:center; padding:40px;">✨ No URLs yet. Create your first short link above!</div>';
                return;
            }

            container.innerHTML = filtered.map(url => `
                <div class="url-item">
                    <div class="url-left">
                        <span class="url-code">${url.code}</span>
                        <span class="url-dest" title="${url.original_url}">${url.original_url.substring(0, 50)}${url.original_url.length > 50 ? '...' : ''}</span>
                        <span class="url-clicks">👆 ${url.clicks} clicks</span>
                        ${url.expired ? '<span style="color:#f44336;">⚠️ Expired</span>' : '<span style="color:#4caf50;">✅ Active</span>'}
                    </div>
                    <div>
                        <button class="qr-btn" onclick="showQr('${url.code}')">📱 QR</button>
                        <button class="copy-btn" onclick="copyToClipboard('http://localhost:5000/${url.code}')">📋 Copy</button>
                    </div>
                </div>
            `).join('');
        }

        function filterUrls(filter) {
            currentFilter = filter;
            renderUrls();
            document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
            event.target.classList.add('active');
        }

        function searchUrls() {
            const term = document.getElementById('searchInput').value.toLowerCase();
            const filtered = allUrls.filter(u => u.code.toLowerCase().includes(term) || u.original_url.toLowerCase().includes(term));
            const container = document.getElementById('urlsList');
            
            if (filtered.length === 0) {
                container.innerHTML = '<div style="text-align:center; padding:40px;">🔍 No matching URLs found</div>';
                return;
            }
            
            container.innerHTML = filtered.map(url => `
                <div class="url-item">
                    <div class="url-left">
                        <span class="url-code">${url.code}</span>
                        <span class="url-dest">${url.original_url.substring(0, 50)}${url.original_url.length > 50 ? '...' : ''}</span>
                        <span class="url-clicks">👆 ${url.clicks} clicks</span>
                    </div>
                    <div>
                        <button class="qr-btn" onclick="showQr('${url.code}')">📱 QR</button>
                        <button class="copy-btn" onclick="copyToClipboard('http://localhost:5000/${url.code}')">📋 Copy</button>
                    </div>
                </div>
            `).join('');
        }

        async function showQr(code) {
            const modal = document.getElementById('qrModal');
            document.getElementById('qrImage').src = `/qr/${code}`;
            document.getElementById('qrUrl').innerHTML = `http://localhost:5000/${code}`;
            modal.style.display = 'flex';
        }

        function closeQrModal() {
            document.getElementById('qrModal').style.display = 'none';
        }

        function copyToClipboard(text) {
            navigator.clipboard.writeText(text);
            alert('✅ Copied to clipboard: ' + text);
        }

        document.getElementById('shortenForm').onsubmit = async (e) => {
            e.preventDefault();
            const longUrl = document.getElementById('longUrl').value;
            const customCode = document.getElementById('customCode').value;
            const expiryDays = parseInt(document.getElementById('expiryDays').value);

            const response = await fetch('/shorten', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: longUrl, custom_code: customCode, expiry_days: expiryDays })
            });

            const data = await response.json();
            
            if (response.ok) {
                document.getElementById('resultCard').style.display = 'block';
                document.getElementById('resultContent').innerHTML = `
                    <h3>✅ Success!</h3>
                    <p><strong>Short URL:</strong> <a href="${data.short_url}" target="_blank">${data.short_url}</a></p>
                    <p><strong>Expires:</strong> ${new Date(data.expires_at).toLocaleDateString()}</p>
                    <button class="qr-btn" onclick="showQr('${data.short_code}')" style="width:auto; background:#667eea; color:white; margin-top:10px;">📱 Show QR Code</button>
                    <button class="copy-btn" onclick="copyToClipboard('${data.short_url}')" style="width:auto; background:#667eea; color:white;">📋 Copy URL</button>
                `;
                document.getElementById('longUrl').value = '';
                document.getElementById('customCode').value = '';
                loadUrls();
                loadStats();
            } else {
                alert('Error: ' + data.error);
            }
        };

        loadStats();
        loadUrls();

        window.onclick = function(event) {
            const modal = document.getElementById('qrModal');
            if (event.target === modal) {
                closeQrModal();
            }
        }
    </script>
</body>
</html>
"""

STATS_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Shortly - Analytics Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background: #0a0e2a; color: white; padding: 40px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .card { background: rgba(255,255,255,0.08); border-radius: 20px; padding: 30px; margin-bottom: 30px; }
        h1 { background: linear-gradient(135deg, #667eea, #764ba2); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 20px; }
        .stats-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 30px; }
        .stat-card { background: rgba(255,255,255,0.08); border-radius: 20px; padding: 20px; text-align: center; }
        .stat-number { font-size: 36px; font-weight: bold; color: #667eea; }
        canvas { max-height: 300px; }
        .back-link { color: #667eea; text-decoration: none; display: inline-block; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Analytics Dashboard</h1>
        
        <div class="stats-grid">
            <div class="stat-card"><div class="stat-number" id="totalUrls">0</div><div>Total URLs</div></div>
            <div class="stat-card"><div class="stat-number" id="totalClicks">0</div><div>Total Clicks</div></div>
            <div class="stat-card"><div class="stat-number" id="avgClicks">0</div><div>Avg Clicks/URL</div></div>
        </div>
        
        <div class="card">
            <h3>Top Performing URLs</h3>
            <canvas id="topUrlsChart"></canvas>
        </div>
        
        <div class="card">
            <h3>All URLs</h3>
            <div id="tableData"></div>
        </div>
        
        <a href="/" class="back-link">← Back to Shortener</a>
    </div>
    
    <script>
        fetch('/api/stats')
            .then(r => r.json())
            .then(data => {
                document.getElementById('totalUrls').innerText = data.total_urls;
                document.getElementById('totalClicks').innerText = data.total_clicks;
                document.getElementById('avgClicks').innerText = data.avg_clicks;
                
                const top5 = data.urls.sort((a,b) => b.clicks - a.clicks).slice(0,5);
                new Chart(document.getElementById('topUrlsChart'), {
                    type: 'bar',
                    data: { labels: top5.map(u => u.code), datasets: [{ label: 'Clicks', data: top5.map(u => u.clicks), backgroundColor: '#667eea', borderRadius: 10 }] },
                    options: { responsive: true, plugins: { legend: { labels: { color: 'white' } } }, scales: { y: { ticks: { color: 'white' } }, x: { ticks: { color: 'white' } } } }
                });
                
                let html = '<table style="width:100%; border-collapse: collapse;"><tr><th>Code</th><th>Original URL</th><th>Clicks</th><th>Status</th></tr>';
                data.urls.forEach(u => {
                    html += `<tr style="border-bottom:1px solid rgba(255,255,255,0.1);"><td style="padding:10px;">${u.code}</td><td style="padding:10px;">${u.original_url.substring(0, 60)}...</td><td style="padding:10px;">${u.clicks}</td><td style="padding:10px;">${u.expired ? 'Expired' : 'Active'}</td></tr>`;
                });
                html += '</table>';
                document.getElementById('tableData').innerHTML = html;
            });
    </script>
</body>
</html>
"""

# ============ ROUTES ============
@app.route('/')
def home():
    return HOME_PAGE

@app.route('/stats')
def stats():
    return STATS_PAGE

@app.route('/shorten', methods=['POST'])
def shorten():
    data = request.get_json()
    long_url = data.get('url')
    custom_code = data.get('custom_code', '').strip()
    expiry_days = data.get('expiry_days', 7)
    
    if not long_url:
        return {'error': 'URL required'}, 400
    
    if not long_url.startswith(('http://', 'https://')):
        long_url = 'https://' + long_url
    
    if custom_code and custom_code in urls:
        return {'error': 'Custom code already taken'}, 400
    
    short_code = custom_code if custom_code else make_short_code()
    
    expires_at = time.time() + (expiry_days * 24 * 60 * 60)
    
    urls[short_code] = {
        'url': long_url,
        'expires_at': expires_at,
        'created_at': time.time()
    }
    clicks[short_code] = 0
    
    return {
        'short_url': f"http://localhost:5000/{short_code}",
        'short_code': short_code,
        'expires_at': expires_at
    }

@app.route('/<code>')
def redirect_to_url(code):
    if code in urls:
        link_data = urls[code]
        if time.time() > link_data['expires_at']:
            return "⏰ This link has expired!", 410
        
        clicks[code] = clicks.get(code, 0) + 1
        return redirect(link_data['url'])
    
    return "🔗 URL not found!", 404

@app.route('/qr/<code>')
def get_qr(code):
    if code in urls:
        short_url = f"http://localhost:5000/{code}"
        qr_buffer = generate_qr(short_url)
        return send_file(qr_buffer, mimetype='image/png')
    return "Not found", 404

@app.route('/api/urls')
def get_urls():
    url_list = []
    for code, data in urls.items():
        url_list.append({
            'code': code,
            'original_url': data['url'],
            'clicks': clicks.get(code, 0),
            'expired': time.time() > data['expires_at'],
            'expires_at': data['expires_at']
        })
    return url_list

@app.route('/api/stats')
def get_stats():
    url_list = []
    total_clicks = 0
    active = 0
    for code, data in urls.items():
        is_expired = time.time() > data['expires_at']
        click_count = clicks.get(code, 0)
        total_clicks += click_count
        if not is_expired:
            active += 1
        url_list.append({
            'code': code,
            'original_url': data['url'],
            'clicks': click_count,
            'expired': is_expired
        })
    
    return {
        'total_urls': len(urls),
        'total_clicks': total_clicks,
        'active_urls': active,
        'avg_clicks': round(total_clicks / len(urls), 1) if urls else 0,
        'urls': url_list
    }

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 SHORTLY - URL Shortener is running!")
    print("=" * 50)
    print("📱 Open: http://localhost:5000")
    print("📊 Stats: http://localhost:5000/stats")
    print("=" * 50)
    app.run(debug=True, host='localhost', port=5000)