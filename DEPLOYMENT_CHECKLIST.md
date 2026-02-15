# 📋 GramSathi AI Deployment Checklist

Use this checklist to track your deployment progress.

---

## ✅ Phase 1: Push Changes to GitHub

- [ ] Review the changes made to your repository
- [ ] Push the commits to GitHub:
  ```bash
  git push origin main
  ```
- [ ] Verify changes appear on GitHub

---

## ✅ Phase 2: Deploy Frontend to Netlify

### 2.1 Initial Setup
- [ ] Go to [Netlify](https://app.netlify.com)
- [ ] Click "Add new site" → "Import an existing project"
- [ ] Connect to GitHub and select: `Abhishek-Varma776/Gramsathi`
- [ ] Verify settings:
  - Build command: `bash netlify-build.sh`
  - Publish directory: `frontend`
- [ ] Click "Deploy site"
- [ ] Wait for deployment to complete
- [ ] Note your Netlify URL: `https://____________.netlify.app`

### 2.2 Initial Test
- [ ] Visit your Netlify URL
- [ ] Confirm the page loads with new design
- [ ] Should see "API Disconnected" message (expected at this stage)

---

## ✅ Phase 3: Set Up Databases

### 3.1 MongoDB Atlas
- [ ] Go to [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas)
- [ ] Create a free cluster
- [ ] Create database user with password
- [ ] Get connection string
- [ ] Copy connection string: `mongodb+srv://____________`
- [ ] Add IP: `0.0.0.0/0` to IP Access List (for testing)

### 3.2 Redis Cloud
- [ ] Go to [redis.com/try-free](https://redis.com/try-free/)
- [ ] Create a free database
- [ ] Get connection string
- [ ] Copy connection string: `redis://____________`

### 3.3 Elasticsearch (Optional)
- [ ] Choose option:
  - [ ] Option A: Use Elastic Cloud (14-day trial)
  - [ ] Option B: Use Bonsai (free tier)
  - [ ] Option C: Skip for now (set `ELASTICSEARCH_ENABLED=false`)

---

## ✅ Phase 4: Get API Keys

### 4.1 OpenAI API Key (Required)
- [ ] Go to [platform.openai.com](https://platform.openai.com)
- [ ] Create API key
- [ ] Copy key: `sk-____________`
- [ ] Add billing method (if needed)

### 4.2 Google Cloud (Optional - for voice)
- [ ] Enable Speech-to-Text API
- [ ] Enable Text-to-Speech API
- [ ] Create service account
- [ ] Download JSON credentials

### 4.3 Azure Speech (Optional - alternative)
- [ ] Create Azure account
- [ ] Create Speech resource
- [ ] Get key and region

---

## ✅ Phase 5: Deploy Backend

### 5.1 Choose Platform
- [ ] Option A: Render (Recommended)
- [ ] Option B: Railway
- [ ] Option C: Fly.io
- [ ] Option D: Other

### 5.2 Deploy to Render

#### Create Service
- [ ] Go to [render.com](https://render.com)
- [ ] Click "New +" → "Web Service"
- [ ] Connect GitHub: `Abhishek-Varma776/Gramsathi`
- [ ] Name: `gramsathi-api`
- [ ] Region: Choose closest to your users
- [ ] Branch: `main`
- [ ] Build Command: `pip install -r requirements.txt`
- [ ] Start Command: `uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port $PORT`

#### Set Environment Variables
Copy these to Render → Environment tab:

- [ ] `OPENAI_API_KEY` = `[Your OpenAI key]`
- [ ] `MONGO_URL` = `[Your MongoDB connection string]`
- [ ] `REDIS_URL` = `[Your Redis connection string]`
- [ ] `ELASTICSEARCH_URL` = `[Your Elasticsearch URL or leave empty]`
- [ ] `SECRET_KEY` = `[Generate random string - use: openssl rand -hex 32]`
- [ ] `CORS_ORIGINS` = `https://your-site.netlify.app` (use your actual Netlify URL)
- [ ] `PORT` = `8001` (if not auto-set)

Optional (for voice features):
- [ ] `GOOGLE_APPLICATION_CREDENTIALS` = `[Path or JSON]`
- [ ] `AZURE_SPEECH_KEY` = `[Your Azure key]`
- [ ] `AZURE_SPEECH_REGION` = `[Azure region]`

#### Deploy
- [ ] Click "Create Web Service"
- [ ] Wait for build to complete (5-10 minutes)
- [ ] Note your backend URL: `https://____________.onrender.com`

---

## ✅ Phase 6: Connect Frontend to Backend

### 6.1 Configure Netlify
- [ ] Go to Netlify Dashboard
- [ ] Select your site
- [ ] Go to: Site settings → Environment variables
- [ ] Click "Add a variable"
- [ ] Add:
  - Key: `VITE_API_URL`
  - Value: `[Your Render backend URL]`
  Example: `https://gramsathi-api.onrender.com`
- [ ] Click "Save"

### 6.2 Redeploy Frontend
- [ ] Go to: Deploys tab
- [ ] Click "Trigger deploy" → "Deploy site"
- [ ] Wait for deployment (1-2 minutes)

---

## ✅ Phase 7: Test Everything

### 7.1 Backend Health Check
- [ ] Visit: `https://your-backend.onrender.com/health`
- [ ] Should see: `{"status": "healthy", ...}`
- [ ] If error, check backend logs

### 7.2 API Documentation
- [ ] Visit: `https://your-backend.onrender.com/docs`
- [ ] Should see: FastAPI Swagger UI
- [ ] Explore available endpoints

### 7.3 Frontend Connection
- [ ] Visit: `https://your-site.netlify.app`
- [ ] Should see: "API Connected & Ready" (green banner) ✅
- [ ] If red, troubleshoot (see below)

### 7.4 Test Query
- [ ] Enter test question: "What government schemes are available for farmers?"
- [ ] Select language: Telugu / Hindi / English
- [ ] Click "Get Answer"
- [ ] Should receive response in 3-5 seconds
- [ ] Check:
  - [ ] Response text is displayed
  - [ ] Query ID is shown
  - [ ] Language detection works
  - [ ] Processing time is displayed
  - [ ] No errors in browser console (F12)

### 7.5 Test Multiple Languages
- [ ] Test Telugu query: "రైతులకు ప్రభుత్వ పథకాలు ఏమిటి?"
- [ ] Test Hindi query: "किसानों के लिए कौन सी सरकारी योजनाएं उपलब्ध हैं?"
- [ ] Test English query: "What are the government schemes for farmers?"
- [ ] All should work correctly

---

## ✅ Phase 8: Troubleshooting (if needed)

### Issue: "API Disconnected" (Red Banner)

#### Check Backend:
- [ ] Is backend deployed and running?
- [ ] Visit backend health endpoint
- [ ] Check backend logs in Render dashboard
- [ ] Verify all environment variables are set

#### Check Frontend:
- [ ] Is `VITE_API_URL` set in Netlify?
- [ ] Did you redeploy after setting it?
- [ ] Check browser console (F12) for errors
- [ ] Verify URL format: `https://...` (no trailing slash)

### Issue: CORS Error in Console

- [ ] Check `CORS_ORIGINS` in backend environment variables
- [ ] Should include: `https://your-site.netlify.app`
- [ ] Format: No trailing slash, comma-separated for multiple origins
- [ ] Example: `https://site.netlify.app,http://localhost:3000`
- [ ] Restart backend after changing

### Issue: Database Connection Failed

- [ ] Verify MongoDB connection string is correct
- [ ] Check MongoDB Atlas IP whitelist includes `0.0.0.0/0`
- [ ] Test connection string with `mongosh`
- [ ] Check database user has read/write permissions

### Issue: Backend Build Fails

- [ ] Check requirements.txt is present
- [ ] Check all Python packages are available
- [ ] Review build logs for specific errors
- [ ] Consider using Docker deployment if issues persist

### Issue: Queries Return Errors

- [ ] Check `OPENAI_API_KEY` is set correctly
- [ ] Verify OpenAI account has credits
- [ ] Check backend logs for specific errors
- [ ] Test OpenAI key separately

---

## ✅ Phase 9: Optional Enhancements

### 9.1 Custom Domain (Optional)
- [ ] Purchase domain (Namecheap, GoDaddy, etc.)
- [ ] Add to Netlify: Site settings → Domain management
- [ ] Configure DNS records
- [ ] Update `CORS_ORIGINS` in backend with new domain

### 9.2 Enable Voice Features (Optional)
- [ ] Set up Google Cloud or Azure credentials
- [ ] Add credentials to backend environment
- [ ] Update frontend to enable voice tab
- [ ] Test voice input/output

### 9.3 Monitoring (Optional)
- [ ] Set up Sentry for error tracking
- [ ] Add Google Analytics or Plausible
- [ ] Configure uptime monitoring (UptimeRobot)
- [ ] Set up log aggregation

### 9.4 Performance Optimization (Optional)
- [ ] Enable Redis caching in backend
- [ ] Configure CDN for static assets
- [ ] Set up database indexes
- [ ] Monitor and optimize query performance

---

## ✅ Phase 10: Production Ready

### Security
- [ ] Change `SECRET_KEY` to strong random string
- [ ] Restrict MongoDB IP whitelist to backend IP only
- [ ] Enable HTTPS (automatic on Netlify/Render)
- [ ] Review and minimize API key permissions
- [ ] Set up environment-specific configurations

### Documentation
- [ ] Update README with your deployment URLs
- [ ] Document any custom configurations
- [ ] Add troubleshooting notes specific to your setup
- [ ] Create user guide for end users

### Monitoring
- [ ] Set up health check monitoring
- [ ] Configure error alerting
- [ ] Monitor API usage and costs
- [ ] Set up backup strategy for databases

---

## 🎉 Success Criteria

Your deployment is successful when:

✅ Frontend loads at your Netlify URL
✅ "API Connected & Ready" banner shows green
✅ Backend health endpoint returns healthy status
✅ Test queries work in all three languages
✅ No errors in browser console
✅ Response time is reasonable (< 5 seconds)
✅ Follow-up questions appear (if applicable)
✅ All metadata displays correctly

---

## 📞 Need Help?

If you're stuck:

1. **Check Documentation**:
   - [ ] Read `NETLIFY_DEPLOYMENT_GUIDE.md`
   - [ ] Check `DEPLOYMENT_FIX_SUMMARY.md`
   - [ ] Review `frontend/README.md`

2. **Check Logs**:
   - [ ] Backend logs in Render dashboard
   - [ ] Browser console (F12) for frontend errors
   - [ ] Netlify build logs

3. **Verify Configuration**:
   - [ ] All environment variables set correctly
   - [ ] No typos in URLs or keys
   - [ ] Correct formatting (no trailing slashes, etc.)

4. **Test Components Separately**:
   - [ ] Test backend health endpoint directly
   - [ ] Test API endpoints with curl or Postman
   - [ ] Test frontend locally with local backend

---

## 📊 Deployment Status

Current Status: [ ] Not Started | [ ] In Progress | [ ] Completed

- Started: ___________
- Completed: ___________
- Frontend URL: ___________
- Backend URL: ___________

---

**Good luck with your deployment! 🚀**
**Made with ❤️ for Rural India**
