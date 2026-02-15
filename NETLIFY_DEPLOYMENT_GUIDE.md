# 🚀 Deployment Guide for GramSathi AI

This guide covers deploying the GramSathi AI application with:
- **Frontend**: Netlify (Static hosting)
- **Backend**: Render/Railway/Fly.io (API hosting)

---

## 📋 Overview

GramSathi AI is a **full-stack application** that requires separate deployment for frontend and backend:

- **Frontend**: Static HTML/JS (can be deployed to Netlify)
- **Backend**: FastAPI Python server with MongoDB, Redis, and Elasticsearch dependencies

---

## 🌐 Part 1: Deploy Frontend to Netlify

### Step 1: Prepare the Repository

Your repository is already configured! The `netlify.toml` file is set up to deploy the `frontend/` directory.

### Step 2: Connect to Netlify

1. Go to [Netlify](https://www.netlify.com/)
2. Click **"Add new site"** → **"Import an existing project"**
3. Connect your GitHub repository: `Abhishek-Varma776/Gramsathi`
4. Netlify will auto-detect the `netlify.toml` configuration

### Step 3: Configure Build Settings

Netlify should automatically use these settings from `netlify.toml`:
- **Build command**: (none - static files only)
- **Publish directory**: `frontend`

### Step 4: Set Environment Variable

**IMPORTANT**: After deploying your backend (see Part 2), you need to configure the frontend to connect to it.

1. In Netlify Dashboard, go to **Site settings** → **Environment variables**
2. Add a new variable:
   - **Key**: `VITE_API_URL`
   - **Value**: Your backend URL (e.g., `https://gramsathi-api.onrender.com`)
3. **Redeploy** the site after setting the environment variable

### Step 5: Deploy

1. Click **"Deploy site"**
2. Wait for the build to complete
3. Your frontend will be live at: `https://your-site-name.netlify.app`

### Testing the Frontend

1. Visit your Netlify URL
2. You'll see an "API Disconnected" message initially (this is expected)
3. After deploying the backend and setting `VITE_API_URL`, the frontend will connect automatically

---

## 🖥️ Part 2: Deploy Backend API

You have multiple options for deploying the backend. Choose the one that fits your needs:

### Option A: Deploy to Render (Recommended - Free Tier Available)

#### Prerequisites
- Render account: [render.com](https://render.com)
- MongoDB Atlas account (free tier): [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas)
- Redis Cloud account (free tier): [redis.com/try-free](https://redis.com/try-free/)

#### Steps:

1. **Create a Web Service on Render**
   - Go to Render Dashboard → **"New +"** → **"Web Service"**
   - Connect your GitHub repository: `Abhishek-Varma776/Gramsathi`
   - Choose a name: `gramsathi-api`

2. **Configure Build Settings**
   ```
   Build Command: pip install -r requirements.txt
   Start Command: uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port $PORT
   ```

3. **Set Environment Variables**
   
   In Render Dashboard → Your Service → **Environment** tab, add:

   ```bash
   # Required AI Service Keys
   OPENAI_API_KEY=your_openai_api_key_here
   
   # Database URLs (from MongoDB Atlas, Redis Cloud)
   MONGO_URL=mongodb+srv://username:password@cluster.mongodb.net/gramsathi?retryWrites=true&w=majority
   REDIS_URL=redis://default:password@redis-host:port
   ELASTICSEARCH_URL=http://elasticsearch-host:9200
   
   # Optional: Google Cloud & Azure (if using voice features)
   GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json
   AZURE_SPEECH_KEY=your_azure_key
   AZURE_SPEECH_REGION=your_region
   
   # Security
   SECRET_KEY=your-secret-key-here-use-strong-random-string
   
   # CORS Settings
   CORS_ORIGINS=https://your-site-name.netlify.app,http://localhost:3000
   ```

4. **Deploy**
   - Click **"Create Web Service"**
   - Render will build and deploy your backend
   - Your API will be available at: `https://gramsathi-api.onrender.com`

5. **Update Frontend**
   - Go back to Netlify
   - Set `VITE_API_URL` to your Render URL: `https://gramsathi-api.onrender.com`
   - Redeploy the frontend

---

### Option B: Deploy to Railway

#### Prerequisites
- Railway account: [railway.app](https://railway.app)
- Database services (MongoDB, Redis, Elasticsearch)

#### Steps:

1. **Create a New Project**
   - Go to Railway Dashboard → **"New Project"**
   - Select **"Deploy from GitHub repo"**
   - Choose: `Abhishek-Varma776/Gramsathi`

2. **Add Environment Variables**
   
   In Railway → Your Project → **Variables** tab:
   
   ```bash
   OPENAI_API_KEY=your_openai_api_key_here
   MONGO_URL=mongodb+srv://...
   REDIS_URL=redis://...
   ELASTICSEARCH_URL=http://...
   SECRET_KEY=your-secret-key
   CORS_ORIGINS=https://your-site-name.netlify.app
   PORT=8001
   ```

3. **Configure Start Command**
   
   In Railway → **Settings** → **Start Command**:
   ```bash
   uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port $PORT
   ```

4. **Deploy**
   - Railway will automatically deploy
   - Get your Railway URL from the dashboard

5. **Update Frontend**
   - Set `VITE_API_URL` in Netlify to your Railway URL
   - Redeploy

---

### Option C: Deploy with Docker (Render/Fly.io/Railway)

Your project includes `Dockerfile` and `docker-compose.yml` for containerized deployment.

#### For Render with Docker:

1. In Render, create a new **"Web Service"**
2. Choose **"Docker"** as the runtime
3. Use the existing `Dockerfile` in your repo
4. Set environment variables as shown above
5. Deploy

#### For Fly.io:

1. Install Fly CLI: `curl -L https://fly.io/install.sh | sh`
2. Login: `fly auth login`
3. Create `fly.toml` in the root:

```toml
app = "gramsathi-api"

[build]
  dockerfile = "Dockerfile"

[env]
  PORT = "8001"

[[services]]
  internal_port = 8001
  protocol = "tcp"

  [[services.ports]]
    handlers = ["http"]
    port = 80

  [[services.ports]]
    handlers = ["tls", "http"]
    port = 443
```

4. Deploy: `fly deploy`
5. Set secrets: `fly secrets set OPENAI_API_KEY=xxx MONGO_URL=xxx`

---

## 🗄️ Part 3: Set Up Databases

### MongoDB Atlas (Free Tier)

1. Go to [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas)
2. Create a free cluster
3. Create a database user
4. Get connection string: `mongodb+srv://username:password@cluster.mongodb.net/gramsathi`
5. Add your backend hosting IP to IP whitelist (or use `0.0.0.0/0` for testing)

### Redis Cloud (Free Tier)

1. Go to [redis.com/try-free](https://redis.com/try-free/)
2. Create a free database
3. Get connection string: `redis://default:password@host:port`

### Elasticsearch Options

**Option 1: Elastic Cloud** (14-day free trial)
- [cloud.elastic.co](https://cloud.elastic.co)

**Option 2: Bonsai Elasticsearch** (Free tier on Heroku)
- [bonsai.io](https://bonsai.io)

**Option 3: Disable Elasticsearch** (for testing)
- Set `ELASTICSEARCH_ENABLED=false` in environment variables
- Search features will be disabled but the app will work

---

## 🔐 Part 4: Configure API Keys

### Required API Keys:

1. **OpenAI API Key** (Required for AI responses)
   - Get from: [platform.openai.com](https://platform.openai.com)
   - Set as: `OPENAI_API_KEY`

2. **Google Cloud Speech** (Optional - for voice features)
   - Enable Speech-to-Text & Text-to-Speech APIs
   - Download service account JSON
   - Set as: `GOOGLE_APPLICATION_CREDENTIALS`

3. **Azure Speech Services** (Optional - alternative voice provider)
   - Get from Azure Portal
   - Set as: `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION`

---

## ✅ Part 5: Verify Deployment

### Check Backend Health

Visit: `https://your-backend-url.com/health`

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "..."
}
```

### Check API Documentation

Visit: `https://your-backend-url.com/docs`

You should see the FastAPI Swagger documentation.

### Test Frontend Connection

1. Visit your Netlify URL: `https://your-site-name.netlify.app`
2. You should see **"API Connected & Ready"** banner
3. Try a test query: "What government schemes are available for farmers?"

---

## 🔧 Troubleshooting

### Frontend shows "API Disconnected"

**Cause**: Backend is not running or `VITE_API_URL` is not set correctly.

**Solution**:
1. Check backend is deployed and healthy: `curl https://your-backend-url.com/health`
2. Verify `VITE_API_URL` is set in Netlify environment variables
3. Redeploy frontend after setting the variable

### CORS Errors in Browser Console

**Cause**: Backend CORS settings don't include your Netlify URL.

**Solution**:
1. Add your Netlify URL to `CORS_ORIGINS` environment variable in backend
2. Format: `https://your-site.netlify.app,http://localhost:3000`
3. Restart backend service

### "Database connection failed"

**Cause**: MongoDB/Redis connection string is incorrect or IP not whitelisted.

**Solution**:
1. Verify connection strings in environment variables
2. Check MongoDB Atlas IP whitelist
3. Test connection locally: `mongosh "your-connection-string"`

### Backend deployment fails with dependency errors

**Cause**: Some Python packages require system libraries.

**Solution**:
1. If using Render, try adding a `render.yaml`:
```yaml
services:
  - type: web
    name: gramsathi-api
    env: python
    buildCommand: "pip install -r requirements.txt"
    startCommand: "uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port $PORT"
```

2. Or switch to Docker deployment for better dependency management

---

## 📊 Monitoring & Logs

### View Backend Logs

- **Render**: Dashboard → Your Service → Logs
- **Railway**: Dashboard → Your Project → Deployments → View Logs
- **Fly.io**: `fly logs`

### Monitor Performance

- Backend includes Prometheus metrics at `/metrics`
- Health check at `/health`
- API docs at `/docs`

---

## 🚀 Quick Start Summary

1. **Deploy Frontend to Netlify** ✅
   - Push to GitHub
   - Connect to Netlify
   - Auto-deploys from `frontend/` directory

2. **Set Up Databases** ✅
   - MongoDB Atlas (free tier)
   - Redis Cloud (free tier)
   - Elasticsearch (optional)

3. **Deploy Backend to Render** ✅
   - Connect GitHub repo
   - Set environment variables
   - Deploy

4. **Connect Frontend to Backend** ✅
   - Set `VITE_API_URL` in Netlify
   - Redeploy frontend

5. **Test Everything** ✅
   - Visit Netlify URL
   - Try a query
   - Check API connection status

---

## 📝 Environment Variables Reference

### Backend Environment Variables

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `OPENAI_API_KEY` | Yes | OpenAI API key | `sk-...` |
| `MONGO_URL` | Yes | MongoDB connection string | `mongodb+srv://...` |
| `REDIS_URL` | Yes | Redis connection string | `redis://...` |
| `ELASTICSEARCH_URL` | No | Elasticsearch URL | `http://...` |
| `SECRET_KEY` | Yes | Secret key for JWT | Random string |
| `CORS_ORIGINS` | Yes | Allowed origins | `https://site.netlify.app` |
| `GOOGLE_APPLICATION_CREDENTIALS` | No | Path to GCP credentials | `/app/credentials.json` |
| `AZURE_SPEECH_KEY` | No | Azure Speech API key | `...` |
| `AZURE_SPEECH_REGION` | No | Azure region | `eastus` |

### Frontend Environment Variables (Netlify)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `VITE_API_URL` | Yes | Backend API URL | `https://api.onrender.com` |

---

## 🎯 Next Steps

After successful deployment:

1. **Custom Domain** (Optional)
   - Add custom domain in Netlify
   - Update `CORS_ORIGINS` in backend

2. **Enable Voice Features**
   - Set up Google Cloud or Azure credentials
   - Update frontend to enable voice tab

3. **Monitoring**
   - Set up error tracking (Sentry)
   - Monitor API usage and costs

4. **Performance**
   - Enable caching in Redis
   - Monitor response times

---

## 📞 Support

If you encounter issues:

1. Check the logs in your hosting platform
2. Verify all environment variables are set correctly
3. Test backend health endpoint
4. Check browser console for errors

---

**Made with ❤️ for Rural India**
