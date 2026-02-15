# 🏗️ GramSathi AI - Architecture & Deployment

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         👥 USERS / CLIENTS                          │
│                    (Mobile, Desktop, Tablet)                        │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             │ HTTPS
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                      🌐 FRONTEND (Netlify)                          │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  • Static HTML/CSS/JavaScript                                 │ │
│  │  • Tailwind CSS for styling                                   │ │
│  │  • No build process required                                  │ │
│  │  • Environment: VITE_API_URL                                  │ │
│  │  • Features:                                                  │ │
│  │    - Multilingual UI (Telugu, Hindi, English)                │ │
│  │    - API status monitoring                                    │ │
│  │    - Example queries                                          │ │
│  │    - Responsive design                                        │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
│  📍 Deployed at: https://your-site.netlify.app                     │
└────────────────────────────┬────────────────────────────────────────┘
                             │
                             │ REST API (CORS Enabled)
                             │ POST /api/v1/voice/text
                             │ GET /health
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                   🖥️ BACKEND API (Render/Railway)                  │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  FastAPI Application (Python 3.9+)                            │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │  API Endpoints:                                          │ │ │
│  │  │  • POST /api/v1/voice/text      - Text queries          │ │ │
│  │  │  • POST /api/v1/voice/audio     - Voice queries         │ │ │
│  │  │  • GET  /health                 - Health check          │ │ │
│  │  │  • GET  /docs                   - API documentation     │ │ │
│  │  │  • GET  /metrics                - Prometheus metrics    │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  │                                                                │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │  Core Services:                                          │ │ │
│  │  │  • Language Detection    (detect user language)         │ │ │
│  │  │  • Intent Classification (understand user intent)       │ │ │
│  │  │  • AI Reasoning          (generate responses)           │ │ │
│  │  │  • Speech Services       (STT/TTS - optional)           │ │ │
│  │  │  • Conversation Manager  (context tracking)             │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
│  📍 Deployed at: https://gramsathi-api.onrender.com                │
└───────────┬──────────────────┬──────────────────┬───────────────────┘
            │                  │                  │
            │                  │                  │
    ┌───────▼────────┐ ┌──────▼────────┐ ┌──────▼──────────┐
    │                │ │               │ │                 │
    │  📊 MongoDB    │ │  ⚡ Redis     │ │  🔍 Elastic     │
    │  Atlas         │ │  Cloud        │ │  search         │
    │                │ │               │ │                 │
    │  • Knowledge   │ │  • Cache      │ │  • Search       │
    │    Base        │ │  • Sessions   │ │    Index        │
    │  • User Data   │ │  • Rate       │ │  • Query        │
    │  • Schemas     │ │    Limiting   │ │    Logs         │
    │                │ │               │ │                 │
    └───────┬────────┘ └──────┬────────┘ └──────┬──────────┘
            │                 │                  │
            └─────────────────┴──────────────────┘
                              │
            External Services (via API Keys)
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
  ┌─────▼──────┐    ┌────────▼────────┐   ┌───────▼────────┐
  │  🤖 OpenAI │    │  🎤 Google      │   │  🎙️ Azure     │
  │            │    │     Cloud        │   │    Speech      │
  │  • GPT-4   │    │                  │   │                │
  │  • Response│    │  • Speech-to-    │   │  • Alternative │
  │    Gen     │    │    Text          │   │    STT/TTS     │
  │            │    │  • Text-to-      │   │                │
  │            │    │    Speech        │   │                │
  └────────────┘    └──────────────────┘   └────────────────┘
```

---

## 🔄 Request Flow

### Text Query Flow:

```
1. User Interaction
   ↓
   User types query: "What government schemes are available for farmers?"
   User selects language: Telugu
   User clicks "Get Answer"
   
2. Frontend (JavaScript)
   ↓
   • Validate input
   • Show loading state
   • Make POST request to: ${VITE_API_URL}/api/v1/voice/text
   • Request body: { text: "...", language: "te" }
   
3. Backend API (FastAPI)
   ↓
   • CORS validation
   • Request validation (Pydantic)
   • Language detection (if not specified)
   • Intent classification
   
4. Service Layer
   ↓
   a) Check Redis cache for similar query
   b) If cache miss:
      ├─ Query knowledge base (MongoDB)
      ├─ Search relevant information (Elasticsearch)
      └─ Generate AI response (OpenAI GPT-4)
   c) Store in cache for future queries
   
5. Response Generation
   ↓
   • Format response in requested language
   • Generate follow-up questions
   • Add metadata (query_id, processing_time)
   • Log query for analytics
   
6. Backend Response
   ↓
   {
     "query_id": "unique-id",
     "transcribed_text": null,
     "detected_language": "te",
     "response_text": "రైతుల కోసం ప్రభుత్వ పథకాలు...",
     "follow_up_questions": [...],
     "session_id": "session-id",
     "processing_time": 2.5
   }
   
7. Frontend Display
   ↓
   • Hide loading state
   • Show response in formatted card
   • Display metadata (query ID, language, time)
   • Show follow-up questions as clickable buttons
   • Update UI state
```

---

## 🌍 Deployment Environments

### Production Architecture:

```
┌──────────────────────────────────────────────────────────────┐
│  PRODUCTION ENVIRONMENT                                      │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  Frontend:                                                   │
│  ├─ Platform: Netlify                                       │
│  ├─ URL: https://your-site.netlify.app                      │
│  ├─ CDN: Netlify Edge (Global)                              │
│  ├─ SSL: Automatic (Let's Encrypt)                          │
│  └─ Build: Auto-deploy on git push                          │
│                                                              │
│  Backend:                                                    │
│  ├─ Platform: Render / Railway                              │
│  ├─ URL: https://gramsathi-api.onrender.com                │
│  ├─ Runtime: Python 3.11                                    │
│  ├─ Server: Uvicorn (ASGI)                                  │
│  ├─ SSL: Automatic                                          │
│  └─ Auto-deploy: On git push to main                        │
│                                                              │
│  Databases:                                                  │
│  ├─ MongoDB: Atlas (Cloud, Multi-Region)                    │
│  ├─ Redis: Redis Cloud (US/EU)                              │
│  └─ Elasticsearch: Elastic Cloud / Bonsai                   │
│                                                              │
│  External Services:                                          │
│  ├─ OpenAI: GPT-4 API                                       │
│  ├─ Google Cloud: Speech Services (Optional)                │
│  └─ Azure: Cognitive Services (Optional)                    │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

### Development/Local Architecture:

```
┌──────────────────────────────────────────────────────────────┐
│  DEVELOPMENT ENVIRONMENT                                     │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  Frontend:                                                   │
│  ├─ Location: /frontend/index.html                          │
│  ├─ Server: Python HTTP server / Live Server                │
│  ├─ URL: http://localhost:3000                              │
│  └─ API URL: http://localhost:8001 (default)                │
│                                                              │
│  Backend:                                                    │
│  ├─ Location: /gramsathi_ai/                                │
│  ├─ Command: uvicorn gramsathi_ai.api.main:app --reload     │
│  ├─ URL: http://localhost:8001                              │
│  └─ Hot reload: Enabled                                     │
│                                                              │
│  Databases:                                                  │
│  ├─ MongoDB: Local or Atlas                                 │
│  ├─ Redis: Local or Redis Cloud                             │
│  └─ Elasticsearch: Local or Cloud (Optional)                │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## 🔐 Security Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  SECURITY LAYERS                                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. Transport Layer                                             │
│     ├─ HTTPS/TLS 1.3 (All connections)                         │
│     ├─ Certificate: Auto-renewed (Let's Encrypt)               │
│     └─ HSTS: Enabled                                            │
│                                                                 │
│  2. Application Layer                                           │
│     ├─ CORS: Configured with allowed origins                   │
│     ├─ Rate Limiting: Redis-based                              │
│     ├─ Input Validation: Pydantic schemas                      │
│     └─ Error Handling: No sensitive info in responses          │
│                                                                 │
│  3. API Security                                                │
│     ├─ API Keys: Environment variables only                    │
│     ├─ Secret Key: Strong random string (JWT)                  │
│     ├─ Request Validation: Size limits, sanitization           │
│     └─ Response Sanitization: No leaked internal data          │
│                                                                 │
│  4. Database Security                                           │
│     ├─ MongoDB: Authentication required, encrypted in transit  │
│     ├─ Redis: Password protected                               │
│     ├─ Connection Strings: Environment variables               │
│     └─ IP Whitelisting: Enabled (production)                   │
│                                                                 │
│  5. Monitoring & Logging                                        │
│     ├─ Health Checks: Regular endpoint monitoring              │
│     ├─ Error Tracking: Structured logging                      │
│     ├─ Audit Logs: Query tracking (no PII)                     │
│     └─ Metrics: Prometheus-compatible                          │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📈 Scalability Strategy

```
Current State (MVP):
├─ Frontend: Netlify CDN (Auto-scales globally)
├─ Backend: Single instance (Render/Railway)
├─ Database: Shared clusters (Free tier)
└─ Expected Load: < 1000 requests/day

Future Scaling (as needed):
├─ Frontend: Already globally distributed via CDN
├─ Backend: 
│   ├─ Horizontal scaling (multiple instances)
│   ├─ Load balancer
│   └─ Auto-scaling based on CPU/Memory
├─ Databases:
│   ├─ MongoDB: Replica sets, sharding
│   ├─ Redis: Redis Cluster
│   └─ Elasticsearch: Multi-node cluster
├─ Caching:
│   ├─ Redis for query results
│   ├─ CDN for static assets
│   └─ Application-level caching
└─ Expected Load: 10,000+ requests/day
```

---

## 🔄 CI/CD Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│  CONTINUOUS DEPLOYMENT PIPELINE                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Developer Workflow:                                            │
│  ┌────────────────────────────────────────────────────────────┐│
│  │ 1. Code Changes                                            ││
│  │    ↓                                                       ││
│  │ 2. Git Commit                                              ││
│  │    ↓                                                       ││
│  │ 3. Git Push to GitHub                                      ││
│  │    ↓                                                       ││
│  │ 4. GitHub Triggers Webhooks                                ││
│  │    ├─→ Netlify (Frontend)                                  ││
│  │    │   ├─ Pull latest code                                 ││
│  │    │   ├─ Run netlify-build.sh                             ││
│  │    │   ├─ Deploy to CDN                                    ││
│  │    │   └─ Live in ~1 min                                   ││
│  │    │                                                       ││
│  │    └─→ Render/Railway (Backend)                            ││
│  │        ├─ Pull latest code                                 ││
│  │        ├─ Install dependencies                             ││
│  │        ├─ Run tests (if configured)                        ││
│  │        ├─ Start uvicorn server                             ││
│  │        └─ Live in ~5 min                                   ││
│  └────────────────────────────────────────────────────────────┘│
│                                                                 │
│  Rollback Strategy:                                             │
│  ├─ Netlify: Instant rollback to previous deploy               │
│  ├─ Render: Rollback via dashboard or API                      │
│  └─ Git: Revert commits and push                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📊 Monitoring & Observability

```
┌─────────────────────────────────────────────────────────────────┐
│  MONITORING STACK                                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Health Checks:                                                 │
│  ├─ Endpoint: /health                                           │
│  ├─ Frequency: Every 5 minutes                                  │
│  ├─ Checks:                                                     │
│  │   ├─ Database connectivity                                   │
│  │   ├─ Redis connectivity                                      │
│  │   ├─ Elasticsearch connectivity                              │
│  │   └─ API response time                                       │
│  └─ Alerts: Email/Slack on failure                              │
│                                                                 │
│  Metrics (Prometheus):                                          │
│  ├─ Request count                                               │
│  ├─ Response time (p50, p95, p99)                               │
│  ├─ Error rate                                                  │
│  ├─ Active connections                                          │
│  └─ Resource usage (CPU, Memory)                                │
│                                                                 │
│  Logs:                                                          │
│  ├─ Structured logging (JSON)                                   │
│  ├─ Log levels: DEBUG, INFO, WARNING, ERROR                     │
│  ├─ Storage: Cloud provider logs                                │
│  └─ Retention: 7-30 days                                        │
│                                                                 │
│  Error Tracking (Optional):                                     │
│  ├─ Sentry for backend errors                                   │
│  ├─ Frontend error boundary                                     │
│  └─ Real-time alerts                                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 💰 Cost Breakdown (Estimated)

```
┌─────────────────────────────────────────────────────────────────┐
│  FREE TIER (Suitable for MVP/Testing)                          │
├─────────────────────────────────────────────────────────────────┤
│  Netlify:             $0/month (100GB bandwidth)                │
│  Render:              $0/month (Free tier, sleeps after 15min)  │
│  MongoDB Atlas:       $0/month (512MB storage)                  │
│  Redis Cloud:         $0/month (30MB storage)                   │
│  Elasticsearch:       $0/month (Bonsai free sandbox)            │
│  ──────────────────────────────────────────────────────────────│
│  TOTAL:               $0/month                                  │
│                                                                 │
│  + OpenAI API:        Pay-as-you-go (~$0.01-0.10 per query)    │
│  + Google Cloud:      Free tier (then pay-as-you-go)            │
│  + Azure:             Free tier (then pay-as-you-go)            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  PRODUCTION TIER (Low Traffic: ~1000 queries/day)              │
├─────────────────────────────────────────────────────────────────┤
│  Netlify:             $0/month (within free tier)               │
│  Render:              $7/month (Starter, always on)             │
│  MongoDB Atlas:       $9/month (M2 cluster)                     │
│  Redis Cloud:         $0/month (still within free tier)         │
│  Elasticsearch:       $0/month (Bonsai free plan)               │
│  ──────────────────────────────────────────────────────────────│
│  Infrastructure:      $16/month                                 │
│                                                                 │
│  + OpenAI API:        ~$30-50/month (1000 queries/day)          │
│  + Other APIs:        ~$0-10/month (optional voice features)    │
│  ──────────────────────────────────────────────────────────────│
│  TOTAL:               ~$46-76/month                             │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│  PRODUCTION TIER (Medium Traffic: ~10,000 queries/day)         │
├─────────────────────────────────────────────────────────────────┤
│  Netlify:             $0/month (still within bandwidth)         │
│  Render:              $25/month (Standard, 1GB RAM)             │
│  MongoDB Atlas:       $25/month (M10 cluster)                   │
│  Redis Cloud:         $5/month (100MB)                          │
│  Elasticsearch:       $45/month (Bonsai Standard)               │
│  ──────────────────────────────────────────────────────────────│
│  Infrastructure:      $100/month                                │
│                                                                 │
│  + OpenAI API:        ~$300-500/month (10k queries/day)         │
│  + Other APIs:        ~$20-50/month (if using voice)            │
│  ──────────────────────────────────────────────────────────────│
│  TOTAL:               ~$420-650/month                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Deployment Summary

Your GramSathi AI is now architected as a modern, scalable application:

✅ **Frontend**: Static, fast, globally distributed via CDN
✅ **Backend**: Containerizable, horizontally scalable API
✅ **Databases**: Managed, reliable, cloud-native
✅ **Security**: HTTPS, CORS, rate limiting, validation
✅ **Monitoring**: Health checks, metrics, logging
✅ **CI/CD**: Auto-deploy on git push
✅ **Cost-Effective**: Start free, scale as needed

**Ready to serve rural India! 🇮🇳**
