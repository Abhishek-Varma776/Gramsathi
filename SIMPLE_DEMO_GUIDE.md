# GramSathi AI - Simple Demo Guide (No Database Required)

## Current Situation

✅ Your application is running
❌ You don't have MongoDB installed
❌ Database has corrupted test data from property-based tests

## Quick Solution: Use the Application WITHOUT Database

The good news is that the application has endpoints that work without needing a database!

### Option 1: Test the Text-Only Endpoint (Works Now!)

This endpoint processes text queries using AI reasoning without needing the knowledge base:

```bash
curl -X POST "http://localhost:8000/api/v1/voice/text-only" ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"Hello! Can you help me?\",\"language\":\"en\"}"
```

**This should work immediately** because it doesn't query the corrupted database.

### Option 2: Clean Up and Restart

The corrupted data is in memory from tests. Simply restart the application:

1. **Stop the current server** (Ctrl+C in the terminal where it's running)

2. **Delete the test data folder**:
```bash
rmdir /s /q .hypothesis
```

3. **Restart the application**:
```bash
python -m uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port 8000 --reload
```

Now the database will be empty (but still in-memory), and you won't get corrupted data errors.

### Option 3: Install MongoDB for Full Functionality

If you want the full knowledge base features (schemes, jobs, education programs), you need MongoDB:

#### Install MongoDB on Windows:

1. **Download MongoDB Community Server**:
   - Go to: https://www.mongodb.com/try/download/community
   - Select Windows, MSI package
   - Download and run the installer

2. **Install with default settings**:
   - Choose "Complete" installation
   - Install MongoDB as a Service (recommended)
   - Install MongoDB Compass (optional GUI tool)

3. **Verify MongoDB is running**:
```bash
# Check if MongoDB service is running
sc query MongoDB
```

4. **Restart your application**:
```bash
python -m uvicorn gramsathi_ai.api.main:app --host 0.0.0.0 --port 8000 --reload
```

5. **Add sample data**:
```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/schemes" ^
  -H "Content-Type: application/json" ^
  -d "{\"name\":{\"en\":\"PM-KISAN\",\"hi\":\"पीएम-किसान\",\"te\":\"పీఎం-కిసాన్\"},\"description\":{\"en\":\"Financial assistance to farmers\",\"hi\":\"किसानों को वित्तीय सहायता\",\"te\":\"రైతులకు ఆర్థిక సహాయం\"},\"ministry\":\"Agriculture\",\"scheme_type\":\"central\",\"benefits\":[\"6000 per year\"],\"keywords\":[\"farmer\",\"agriculture\"]}"
```

## What Each Endpoint Needs

### ✅ Works WITHOUT Database:
- `/` - Root endpoint
- `/health` - Health check
- `/api/v1/voice/health` - Voice service health
- `/api/v1/voice/text-only` - Text queries (AI only, no knowledge base)
- `/docs` - API documentation

### ❌ Needs Database:
- `/api/v1/voice/text` - Full text queries (with knowledge base)
- `/api/v1/voice/upload` - Voice queries
- `/api/v1/knowledge-base/*` - All knowledge base endpoints

## Testing Right Now (Without MongoDB)

### 1. Test Health Check
```bash
curl http://localhost:8000/health
```

### 2. Test API Documentation
Open in browser: http://localhost:8000/docs

### 3. Test Text-Only Query (AI without knowledge base)
```bash
curl -X POST "http://localhost:8000/api/v1/voice/text-only" ^
  -H "Content-Type: application/json" ^
  -d "{\"text\":\"What is your name?\",\"language\":\"en\"}"
```

### 4. Test Voice Service Health
```bash
curl http://localhost:8000/api/v1/voice/health
```

## Why You're Seeing Corrupted Data

The `.hypothesis` folder contains thousands of test files from property-based testing. These tests generate random/fuzzy data to test system robustness. Some of this data ended up in the in-memory database when tests ran.

**Solution**: Delete the `.hypothesis` folder and restart the app.

## Recommended Next Steps

1. **Immediate**: Delete `.hypothesis` folder and restart
2. **Short-term**: Test with text-only endpoint (no database needed)
3. **Long-term**: Install MongoDB for full functionality

## Summary

Your application is working! You just need to either:
- Use it without the knowledge base (text-only mode)
- Install MongoDB to use the full knowledge base features

The "corrupted data" is just test data that got loaded into memory. A simple restart after deleting `.hypothesis` will fix it.
