# 🔗 Sistema de Rastreamento de IP

Sistema completo para gerar links únicos de rastreamento e capturar informações detalhadas dos visitantes, incluindo IP público real, geolocalização e dados do dispositivo.

## ✨ Funcionalidades

- **Geração de Links Únicos**: Crie links personalizados para rastreamento
- **Captura de IP Real**: Detecta automaticamente o IP público real do visitante
- **Geolocalização Precisa**: Obtém país, região, cidade e provedor de internet
- **Análise de Dispositivo**: Detecta tipo de dispositivo, navegador e sistema operacional
- **Dashboard Completo**: Interface moderna para visualizar estatísticas e dados
- **APIs REST**: Endpoints para integração com outros sistemas

## 🚀 Como Usar

### 1. Executar o Sistema
```bash
# Navegar para o diretório do projeto
cd "c:\Users\arauj\Documents\CURSOS E PROJETOS\Link de Rastreamento"

# Executar a aplicação
python app.py
```

### 2. Acessar a Interface
- Abra seu navegador e acesse: `http://localhost:5000`
- A interface principal será carregada automaticamente

### 3. Gerar Links de Rastreamento
1. Preencha o **Nome do Link** (obrigatório)
2. Adicione uma **URL de Redirecionamento** (opcional)
3. Inclua uma **Descrição** (opcional)
4. Clique em **"🚀 Gerar Link de Rastreamento"**
5. Copie o link gerado e compartilhe

### 4. Visualizar Dados Coletados
- As estatísticas são atualizadas automaticamente
- Use o botão **"🔄 Atualizar Dados"** para ver os últimos rastreamentos
- IPs públicos reais são destacados em verde
- IPs locais são mostrados em amarelo

## 📊 Dados Capturados

Para cada clique no link, o sistema coleta:

### Informações de Rede
- **IP Público Real**: Detecta automaticamente o IP público do visitante
- **Geolocalização**: País, região, cidade
- **Provedor de Internet (ISP)**
- **Coordenadas GPS** (latitude/longitude)
- **Fuso Horário**

### Informações do Dispositivo
- **Tipo de Dispositivo**: Desktop, Mobile, Tablet
- **Navegador**: Chrome, Firefox, Safari, Edge, etc.
- **Sistema Operacional**: Windows, macOS, Linux, Android, iOS
- **User Agent Completo**

### Informações de Contexto
- **Data e Hora** do acesso
- **Página de Origem** (Referer)
- **Link Clicado**

## 🔧 APIs Disponíveis

### POST /api/create-link
Cria um novo link de rastreamento
```json
{
  "name": "Nome do Link",
  "redirect_url": "https://exemplo.com",
  "description": "Descrição opcional"
}
```

### GET /api/stats
Retorna estatísticas gerais
```json
{
  "total_links": 5,
  "total_clicks": 23,
  "unique_ips": 15,
  "today_clicks": 8,
  "real_ips": 12
}
```

### GET /api/tracking-data
Retorna os últimos 50 rastreamentos com dados completos

### GET /track/{link_id}
URL de rastreamento que captura os dados do visitante

## 📁 Estrutura de Arquivos

```
Link de Rastreamento/
├── app.py              # Aplicação principal Flask
├── requirements.txt    # Dependências Python
├── README.md          # Documentação
├── tracking_data.json # Dados de rastreamento (criado automaticamente)
└── tracking_links.json # Links criados (criado automaticamente)
```

## 🛠️ Tecnologias Utilizadas

- **Backend**: Python + Flask
- **Frontend**: HTML5 + CSS3 + JavaScript
- **APIs Externas**: 
  - ip-api.com (geolocalização)
  - ipapi.co (fallback)
  - httpbin.org (detecção de IP)
  - ipify.org (fallback IP)
- **Armazenamento**: JSON (sem necessidade de banco de dados)

## 🔒 Recursos de Segurança

- **Detecção de IP Real**: Funciona mesmo em desenvolvimento local
- **Fallback Múltiplo**: Várias APIs para garantir funcionamento
- **Timeout de Requisições**: Evita travamentos
- **Tratamento de Erros**: Sistema robusto com logs detalhados

## 📈 Melhorias Implementadas

### Captura de IP Real
- ✅ Detecta automaticamente quando está em ambiente local
- ✅ Busca o IP público real via APIs externas
- ✅ Sistema de fallback para múltiplas APIs
- ✅ Diferenciação visual entre IPs locais e públicos

### Interface Aprimorada
- ✅ Estatística adicional para "IPs Públicos"
- ✅ Badges coloridos para identificar tipos de IP
- ✅ Destaque visual para registros com IP real
- ✅ Design responsivo e moderno

### APIs Robustas
- ✅ Múltiplas fontes de geolocalização
- ✅ Timeout configurável
- ✅ Logs de erro detalhados
- ✅ Tratamento de exceções

## 🎯 Casos de Uso

1. **Marketing Digital**: Rastrear origem de cliques em campanhas
2. **Análise de Tráfego**: Entender geografia dos visitantes
3. **Segurança**: Monitorar acessos suspeitos
4. **Pesquisa**: Coletar dados demográficos
5. **E-commerce**: Analisar comportamento de compra por região

## 🔄 Próximos Passos

Para expandir o sistema, considere:
- Integração com banco de dados (PostgreSQL/MySQL)
- Sistema de autenticação de usuários
- Exportação de dados (CSV/Excel)
- Gráficos e visualizações avançadas
- API webhooks para notificações
- Sistema de alertas por geolocalização

---

**Desenvolvido com ❤️ usando Python + Flask**
