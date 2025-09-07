from flask import Flask, request, jsonify, render_template_string, redirect, url_for
import json
import uuid
import datetime
import requests
import os
from urllib.parse import unquote

app = Flask(__name__)

# Configurações
DATA_FILE = 'tracking_data.json'
LINKS_FILE = 'tracking_links.json'

# Funções utilitárias
def load_data(filename):
    """Carrega dados do arquivo JSON"""
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_data(filename, data):
    """Salva dados no arquivo JSON"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_ip_info(ip_address):
    """Obtém informações de geolocalização do IP com múltiplas fontes"""
    # Não tentar geolocalizar IPs locais
    if ip_address in ['127.0.0.1', 'localhost', '::1']:
        return {
            'country': 'Local',
            'region': 'Local', 
            'city': 'Local',
            'isp': 'Local',
            'lat': 0,
            'lon': 0,
            'accuracy': 'Local'
        }
    
    geo_results = []
    
    # API 1: ip-api.com (mais precisa para Brasil)
    try:
        response = requests.get(f'http://ip-api.com/json/{ip_address}?fields=status,message,country,regionName,city,isp,lat,lon,timezone,district,zip', timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                geo_results.append({
                    'source': 'ip-api.com',
                    'country': data.get('country', 'Desconhecido'),
                    'region': data.get('regionName', 'Desconhecido'),
                    'city': data.get('city', 'Desconhecido'),
                    'district': data.get('district', ''),
                    'zip': data.get('zip', ''),
                    'isp': data.get('isp', 'Desconhecido'),
                    'lat': data.get('lat', 0),
                    'lon': data.get('lon', 0),
                    'timezone': data.get('timezone', 'Desconhecido')
                })
    except Exception as e:
        print(f"Erro na API ip-api.com: {str(e)}")
    
    # API 2: ipapi.co (boa precisão alternativa)
    try:
        response = requests.get(f'https://ipapi.co/{ip_address}/json/', timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'error' not in data:
                geo_results.append({
                    'source': 'ipapi.co',
                    'country': data.get('country_name', 'Desconhecido'),
                    'region': data.get('region', 'Desconhecido'),
                    'city': data.get('city', 'Desconhecido'),
                    'district': data.get('region_code', ''),
                    'zip': data.get('postal', ''),
                    'isp': data.get('org', 'Desconhecido'),
                    'lat': data.get('latitude', 0),
                    'lon': data.get('longitude', 0),
                    'timezone': data.get('timezone', 'Desconhecido')
                })
    except Exception as e:
        print(f"Erro na API ipapi.co: {str(e)}")
    
    # API 3: ipinfo.io (terceira opção)
    try:
        response = requests.get(f'https://ipinfo.io/{ip_address}/json', timeout=10)
        if response.status_code == 200:
            data = response.json()
            if 'bogon' not in data:
                loc = data.get('loc', '0,0').split(',')
                geo_results.append({
                    'source': 'ipinfo.io',
                    'country': data.get('country', 'Desconhecido'),
                    'region': data.get('region', 'Desconhecido'),
                    'city': data.get('city', 'Desconhecido'),
                    'district': '',
                    'zip': data.get('postal', ''),
                    'isp': data.get('org', 'Desconhecido'),
                    'lat': float(loc[0]) if len(loc) > 0 else 0,
                    'lon': float(loc[1]) if len(loc) > 1 else 0,
                    'timezone': data.get('timezone', 'Desconhecido')
                })
    except Exception as e:
        print(f"Erro na API ipinfo.io: {str(e)}")
    
    if not geo_results:
        return {
            'country': 'Desconhecido',
            'region': 'Desconhecido', 
            'city': 'Desconhecido',
            'isp': 'Desconhecido',
            'lat': 0,
            'lon': 0,
            'timezone': 'Desconhecido',
            'accuracy': 'Baixa - Sem dados',
            'sources': []
        }
    
    # Usar o primeiro resultado como base e adicionar informações extras
    primary = geo_results[0]
    
    # Criar lista de cidades encontradas para mostrar variações
    cities_found = list(set([r['city'] for r in geo_results if r['city'] != 'Desconhecido']))
    regions_found = list(set([r['region'] for r in geo_results if r['region'] != 'Desconhecido']))
    
    # Determinar precisão baseada na consistência dos resultados
    accuracy = 'Alta'
    if len(geo_results) > 1:
        cities_match = len(set([r['city'] for r in geo_results])) == 1
        regions_match = len(set([r['region'] for r in geo_results])) == 1
        
        if not cities_match and not regions_match:
            accuracy = 'Baixa - Dados inconsistentes'
        elif not cities_match:
            accuracy = 'Média - Cidade imprecisa'
        else:
            accuracy = 'Alta - Dados consistentes'
    
    # Adicionar informação sobre cidades alternativas se houver
    city_info = primary['city']
    if len(cities_found) > 1:
        other_cities = [c for c in cities_found if c != primary['city']]
        if other_cities:
            city_info += f" (ou {', '.join(other_cities)})"
    
    return {
        'country': primary['country'],
        'region': primary['region'],
        'city': city_info,
        'district': primary.get('district', ''),
        'zip': primary.get('zip', ''),
        'isp': primary['isp'],
        'lat': primary['lat'],
        'lon': primary['lon'],
        'timezone': primary['timezone'],
        'accuracy': accuracy,
        'sources': [r['source'] for r in geo_results],
        'alternative_cities': cities_found,
        'alternative_regions': regions_found
    }

def get_client_ip():
    """Obtém o IP real do cliente"""
    # Para desenvolvimento local, obter IP público real
    if request.remote_addr in ['127.0.0.1', 'localhost', '::1']:
        try:
            # Tentar obter IP público via serviço externo
            response = requests.get('https://httpbin.org/ip', timeout=5)
            if response.status_code == 200:
                return response.json().get('origin', '127.0.0.1')
        except:
            try:
                # Fallback para outro serviço
                response = requests.get('https://api.ipify.org?format=json', timeout=5)
                if response.status_code == 200:
                    return response.json().get('ip', '127.0.0.1')
            except:
                pass
    
    # Para produção, usar headers de proxy
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    elif request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    else:
        return request.remote_addr

# Rotas principais
@app.route('/')
def index():
    """Página principal com interface de usuário"""
    html_template = '''
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rastreador de IP - Gerador de Links</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.1rem;
            opacity: 0.9;
        }
        
        .content {
            padding: 40px;
        }
        
        .section {
            margin-bottom: 40px;
        }
        
        .section h2 {
            color: #333;
            margin-bottom: 20px;
            font-size: 1.8rem;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #555;
        }
        
        input[type="text"], input[type="url"], textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e1e5e9;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        
        input[type="text"]:focus, input[type="url"]:focus, textarea:focus {
            outline: none;
            border-color: #4facfe;
        }
        
        .btn {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s;
        }
        
        .btn:hover {
            transform: translateY(-2px);
        }
        
        .result {
            background: #f8f9fa;
            border: 2px solid #e9ecef;
            border-radius: 8px;
            padding: 20px;
            margin-top: 20px;
            display: none;
        }
        
        .result.show {
            display: block;
        }
        
        .copy-btn {
            background: #28a745;
            margin-left: 10px;
            padding: 8px 15px;
            font-size: 14px;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        
        .stat-card {
            background: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #4facfe;
        }
        
        .stat-number {
            font-size: 2rem;
            font-weight: bold;
            color: #4facfe;
        }
        
        .stat-label {
            color: #666;
            margin-top: 5px;
        }
        
        .tracking-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        
        .tracking-table th,
        .tracking-table td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        
        .tracking-table th {
            background: #f8f9fa;
            font-weight: 600;
        }
        
        .tracking-table tr:hover {
            background: #f5f5f5;
        }
        
        .ip-badge {
            padding: 4px 8px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 0.9em;
        }
        
        .real-ip .ip-badge {
            background: #28a745;
            color: white;
        }
        
        .local-ip .ip-badge {
            background: #ffc107;
            color: #212529;
        }
        
        .real-ip {
            background: rgba(40, 167, 69, 0.1);
        }
        
        .accuracy-badge {
            padding: 3px 6px;
            border-radius: 3px;
            font-size: 0.8em;
            font-weight: bold;
        }
        
        .high-accuracy {
            background: #28a745;
            color: white;
        }
        
        .medium-accuracy {
            background: #ffc107;
            color: #212529;
        }
        
        .low-accuracy {
            background: #dc3545;
            color: white;
        }
        
        @media (max-width: 768px) {
            .header h1 {
                font-size: 2rem;
            }
            
            .content {
                padding: 20px;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔗 Rastreador de IP</h1>
            <p>Gere links únicos e rastreie visitantes com informações detalhadas</p>
        </div>
        
        <div class="content">
            <!-- Seção de Geração de Links -->
            <div class="section">
                <h2>📝 Gerar Link de Rastreamento</h2>
                <form id="linkForm">
                    <div class="form-group">
                        <label for="linkName">Nome do Link:</label>
                        <input type="text" id="linkName" name="linkName" placeholder="Ex: Campanha Email Marketing" required>
                    </div>
                    
                    <div class="form-group">
                        <label for="redirectUrl">URL de Redirecionamento (opcional):</label>
                        <input type="url" id="redirectUrl" name="redirectUrl" placeholder="https://exemplo.com">
                    </div>
                    
                    <div class="form-group">
                        <label for="description">Descrição (opcional):</label>
                        <textarea id="description" name="description" rows="3" placeholder="Descreva o propósito deste link..."></textarea>
                    </div>
                    
                    <button type="submit" class="btn">🚀 Gerar Link de Rastreamento</button>
                </form>
                
                <div id="linkResult" class="result">
                    <h3>✅ Link Gerado com Sucesso!</h3>
                    <p><strong>Link de Rastreamento:</strong></p>
                    <div style="display: flex; align-items: center; margin: 10px 0;">
                        <input type="text" id="generatedLink" readonly style="flex: 1;">
                        <button class="btn copy-btn" onclick="copyLink()">📋 Copiar</button>
                    </div>
                    <p><strong>ID do Link:</strong> <span id="linkId"></span></p>
                </div>
            </div>
            
            <!-- Seção de Estatísticas -->
            <div class="section">
                <h2>📊 Estatísticas Gerais</h2>
                <div class="stats-grid" id="statsGrid">
                    <div class="stat-card">
                        <div class="stat-number" id="totalLinks">0</div>
                        <div class="stat-label">Links Criados</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="totalClicks">0</div>
                        <div class="stat-label">Total de Cliques</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="uniqueIps">0</div>
                        <div class="stat-label">IPs Únicos</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="todayClicks">0</div>
                        <div class="stat-label">Cliques Hoje</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-number" id="realIps">0</div>
                        <div class="stat-label">IPs Públicos</div>
                    </div>
                </div>
            </div>
            
            <!-- Seção de Dados de Rastreamento -->
            <div class="section">
                <h2>🎯 Últimos Rastreamentos</h2>
                <button class="btn" onclick="loadTrackingData()">🔄 Atualizar Dados</button>
                <div id="trackingData"></div>
            </div>
        </div>
    </div>

    <script>
        // Função para gerar link
        document.getElementById('linkForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const data = {
                name: formData.get('linkName'),
                redirect_url: formData.get('redirectUrl'),
                description: formData.get('description')
            };
            
            try {
                const response = await fetch('/api/create-link', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (result.success) {
                    document.getElementById('generatedLink').value = result.tracking_url;
                    document.getElementById('linkId').textContent = result.link_id;
                    document.getElementById('linkResult').classList.add('show');
                    loadStats();
                } else {
                    alert('Erro ao gerar link: ' + result.message);
                }
            } catch (error) {
                alert('Erro de conexão: ' + error.message);
            }
        });
        
        // Função para copiar link
        function copyLink() {
            const linkInput = document.getElementById('generatedLink');
            linkInput.select();
            document.execCommand('copy');
            
            const btn = event.target;
            const originalText = btn.textContent;
            btn.textContent = '✅ Copiado!';
            setTimeout(() => {
                btn.textContent = originalText;
            }, 2000);
        }
        
        // Função para carregar estatísticas
        async function loadStats() {
            try {
                const response = await fetch('/api/stats');
                const stats = await response.json();
                
                document.getElementById('totalLinks').textContent = stats.total_links;
                document.getElementById('totalClicks').textContent = stats.total_clicks;
                document.getElementById('uniqueIps').textContent = stats.unique_ips;
                document.getElementById('todayClicks').textContent = stats.today_clicks;
                document.getElementById('realIps').textContent = stats.real_ips;
            } catch (error) {
                console.error('Erro ao carregar estatísticas:', error);
            }
        }
        
        // Função para carregar dados de rastreamento
        async function loadTrackingData() {
            try {
                const response = await fetch('/api/tracking-data');
                const data = await response.json();
                
                let html = '<table class="tracking-table">';
                html += '<thead><tr><th>Data/Hora</th><th>IP</th><th>País</th><th>Cidade</th><th>Precisão</th><th>Dispositivo</th><th>Link</th></tr></thead>';
                html += '<tbody>';
                
                data.forEach(item => {
                    const isRealIp = !['127.0.0.1', 'localhost', '::1'].includes(item.ip);
                    const ipClass = isRealIp ? 'real-ip' : 'local-ip';
                    const accuracy = item.geo_info.accuracy || 'Desconhecida';
                    const accuracyClass = accuracy.includes('Alta') ? 'high-accuracy' : 
                                        accuracy.includes('Média') ? 'medium-accuracy' : 'low-accuracy';
                    
                    html += `<tr class="${ipClass}">
                        <td>${new Date(item.timestamp).toLocaleString('pt-BR')}</td>
                        <td><span class="ip-badge ${ipClass}">${item.ip}</span></td>
                        <td>${item.geo_info.country}</td>
                        <td title="Fontes: ${(item.geo_info.sources || []).join(', ')}">${item.geo_info.city}</td>
                        <td><span class="accuracy-badge ${accuracyClass}">${accuracy}</span></td>
                        <td>${item.device_info.device_type}</td>
                        <td>${item.link_name || item.link_id}</td>
                    </tr>`;
                });
                
                html += '</tbody></table>';
                document.getElementById('trackingData').innerHTML = html;
            } catch (error) {
                console.error('Erro ao carregar dados de rastreamento:', error);
            }
        }
        
        // Carregar dados iniciais
        window.addEventListener('load', function() {
            loadStats();
            loadTrackingData();
        });
    </script>
</body>
</html>
    '''
    return render_template_string(html_template)

@app.route('/api/create-link', methods=['POST'])
def create_link():
    """API para criar novo link de rastreamento"""
    try:
        data = request.get_json()
        
        # Gerar ID único para o link
        link_id = str(uuid.uuid4())[:8]
        
        # Carregar links existentes
        links = load_data(LINKS_FILE)
        
        # Criar novo link
        new_link = {
            'id': link_id,
            'name': data.get('name', ''),
            'redirect_url': data.get('redirect_url', ''),
            'description': data.get('description', ''),
            'created_at': datetime.datetime.now().isoformat(),
            'clicks': 0
        }
        
        links[link_id] = new_link
        save_data(LINKS_FILE, links)
        
        # Gerar URL de rastreamento
        tracking_url = f"{request.host_url}track/{link_id}"
        
        return jsonify({
            'success': True,
            'link_id': link_id,
            'tracking_url': tracking_url,
            'message': 'Link criado com sucesso!'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Erro ao criar link: {str(e)}'
        }), 500

@app.route('/track/<link_id>')
def track_click(link_id):
    """Rota para rastrear cliques nos links"""
    try:
        # Obter informações do cliente
        client_ip = get_client_ip()
        user_agent = request.headers.get('User-Agent', '')
        referer = request.headers.get('Referer', '')
        
        # Obter informações de geolocalização
        geo_info = get_ip_info(client_ip)
        
        # Analisar user agent para detectar dispositivo
        device_info = {
            'user_agent': user_agent,
            'device_type': 'Desktop',
            'browser': 'Desconhecido',
            'os': 'Desconhecido'
        }
        
        if 'Mobile' in user_agent or 'Android' in user_agent or 'iPhone' in user_agent:
            device_info['device_type'] = 'Mobile'
        elif 'Tablet' in user_agent or 'iPad' in user_agent:
            device_info['device_type'] = 'Tablet'
            
        # Detectar browser
        if 'Chrome' in user_agent:
            device_info['browser'] = 'Chrome'
        elif 'Firefox' in user_agent:
            device_info['browser'] = 'Firefox'
        elif 'Safari' in user_agent:
            device_info['browser'] = 'Safari'
        elif 'Edge' in user_agent:
            device_info['browser'] = 'Edge'
            
        # Detectar OS
        if 'Windows' in user_agent:
            device_info['os'] = 'Windows'
        elif 'Mac' in user_agent:
            device_info['os'] = 'macOS'
        elif 'Linux' in user_agent:
            device_info['os'] = 'Linux'
        elif 'Android' in user_agent:
            device_info['os'] = 'Android'
        elif 'iOS' in user_agent:
            device_info['os'] = 'iOS'
        
        # Carregar dados de rastreamento
        tracking_data = load_data(DATA_FILE)
        if 'clicks' not in tracking_data:
            tracking_data['clicks'] = []
        
        # Carregar informações do link
        links = load_data(LINKS_FILE)
        link_info = links.get(link_id, {})
        
        # Registrar o clique
        click_data = {
            'id': str(uuid.uuid4()),
            'link_id': link_id,
            'link_name': link_info.get('name', ''),
            'ip': client_ip,
            'timestamp': datetime.datetime.now().isoformat(),
            'geo_info': geo_info,
            'device_info': device_info,
            'referer': referer
        }
        
        tracking_data['clicks'].append(click_data)
        save_data(DATA_FILE, tracking_data)
        
        # Atualizar contador de cliques do link
        if link_id in links:
            links[link_id]['clicks'] = links[link_id].get('clicks', 0) + 1
            save_data(LINKS_FILE, links)
        
        # Redirecionar para URL de destino ou mostrar página de sucesso
        redirect_url = link_info.get('redirect_url')
        if redirect_url:
            return redirect(redirect_url)
        else:
            return render_template_string('''
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Link Rastreado</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0;
        }
        .container {
            background: white;
            padding: 40px;
            border-radius: 15px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            text-align: center;
            max-width: 500px;
        }
        h1 {
            color: #4facfe;
            margin-bottom: 20px;
        }
        p {
            color: #666;
            margin-bottom: 30px;
        }
        .btn {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>✅ Link Rastreado com Sucesso!</h1>
        <p>Suas informações foram registradas. Obrigado por clicar no link!</p>
        <p><strong>Seu IP:</strong> {{ ip }}</p>
        <p><strong>Localização:</strong> {{ location }}</p>
        <a href="/" class="btn">🏠 Voltar ao Início</a>
    </div>
</body>
</html>
            ''', ip=client_ip, location=f"{geo_info['city']}, {geo_info['country']}")
        
    except Exception as e:
        return f"Erro ao processar rastreamento: {str(e)}", 500

@app.route('/api/stats')
def get_stats():
    """API para obter estatísticas gerais"""
    try:
        tracking_data = load_data(DATA_FILE)
        links = load_data(LINKS_FILE)
        
        clicks = tracking_data.get('clicks', [])
        
        # Calcular estatísticas
        total_links = len(links)
        total_clicks = len(clicks)
        unique_ips = len(set(click['ip'] for click in clicks))
        real_ips = len(set(click['ip'] for click in clicks if click['ip'] not in ['127.0.0.1', 'localhost', '::1']))
        
        # Cliques de hoje
        today = datetime.datetime.now().date()
        today_clicks = sum(1 for click in clicks 
                          if datetime.datetime.fromisoformat(click['timestamp']).date() == today)
        
        return jsonify({
            'total_links': total_links,
            'total_clicks': total_clicks,
            'unique_ips': unique_ips,
            'today_clicks': today_clicks,
            'real_ips': real_ips
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tracking-data')
def get_tracking_data():
    """API para obter dados de rastreamento"""
    try:
        tracking_data = load_data(DATA_FILE)
        clicks = tracking_data.get('clicks', [])
        
        # Ordenar por timestamp (mais recentes primeiro)
        clicks.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # Retornar apenas os últimos 50 registros
        return jsonify(clicks[:50])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    
    print("🚀 Iniciando servidor de rastreamento de IP...")
    if debug:
        print("📍 Acesse: http://localhost:5000")
    else:
        print("🌐 Servidor em produção")
    
    app.run(debug=debug, host='0.0.0.0', port=port)
