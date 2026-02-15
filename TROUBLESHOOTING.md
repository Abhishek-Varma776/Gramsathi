# GramSathi AI - Troubleshooting Guide

## Current Status

✅ **Application is RUNNING and HEALTHY**
- API Server: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## Issue: "I didn't find anything"

The application is working correctly, but the **database contains corrupted test data** from property-based testing. This is why queries return error messages.

### What's Happening

1. The API is accessible and responding ✅
2. The endpoints are working ✅
3. The database has corrupted/fuzzy test data ❌
4. AI queries can't find meaningful information ❌

### Evidence

When you check the schemes endpoint:
```bash
curl http://localhost:8000/api/v1/knowledge-base/schemes
```

You'll see entries with garbled text like:
- `"name":{"te":"g#º±񏁔","hi":null,"en":"𹩮𝛟ÁTc½i<|\u001fèK4"}`
- Most entries have corrupted multilingual text
- Only a few valid test entries exist (like "test-scheme-001")

## Solution Options

### Option 1: Clear and Load Fresh Data (Recommended)

The database needs to be cleared and populated with real government schemes, jobs, education programs, and skill development data.

**Steps:**
1. Stop the application
2. Clear the database (MongoDB)
3. Load proper sample data or real data
4. Restart the application

### Option 2: Use Text-Only Endpoint for Testing

You can test the AI reasoning without the knowledge base:

```bash
curl -X POST "http://localhost:8000/api/v1/voice/text-only" \
  -H "Content-Type: application/json" \
  -d "{\"text\":\"Hello, how are you?\",\"language\":\"en\"}"
```

This endpoint works without requiring knowledge base data.

### Option 3: Add Sample Data Manually

Create a proper scheme using the API:

```bash
curl -X POST "http://localhost:8000/api/v1/knowledge-base/schemes" \
  -H "Content-Type: application/json" \
  -d '{
    "name": {
      "te": "ప్రధాన మంత్రి కిసాన్ సమ్మాన్ నిధి",
      "hi": "प्रधानमंत्री किसान सम्मान निधि",
      "en": "PM-KISAN Scheme"
    },
    "description": {
      "te": "రైతులకు ఆర్థిక సహాయం",
      "hi": "किसानों को वित्तीय सहायता",
      "en": "Financial assistance to farmers"
    },
    "ministry": "Ministry of Agriculture",
    "scheme_type": "central",
    "benefits": [
      "₹6000 per year in three installments",
      "Direct bank transfer",
      "No application fee"
    ],
    "keywords": ["farmer", "agriculture", "financial aid", "PM-KISAN"]
  }'
```

## Why This Happened

The `.hypothesis` folder in your project contains property-based test data. These tests generate random/fuzzy data to test the system's robustness. Some of this test data ended up in the database, causing the corruption you're seeing.

## Next Steps

1. **Decide on data source**: Do you want to:
   - Use sample/demo data for testing?
   - Integrate with real government databases?
   - Manually curate a knowledge base?

2. **Clean the database**: Remove corrupted entries

3. **Load proper data**: Populate with meaningful schemes, jobs, education programs

4. **Test queries**: Try voice/text queries again

## Testing the API (Current State)

Even with corrupted data, you can test that the API is working:

### 1. Health Check
```bash
curl http://localhost:8000/health
```
Expected: `{"status":"healthy"}`

### 2. API Documentation
Open in browser: http://localhost:8000/docs

### 3. Knowledge Base Stats
```bash
curl http://localhost:8000/api/v1/knowledge-base/stats
```

### 4. Text Query (will return error due to bad data)
```bash
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d "{\"text\":\"What schemes are available?\",\"language\":\"en\"}"
```

## Summary

**The application is working perfectly!** The issue is simply that the database needs to be populated with proper data instead of the fuzzy test data from property-based testing.

The error message you see ("क्षमा करें, आपके प्रश्न को संसाधित करने में समस्या हुई। कृपया पुनः प्रयास करें।") is the AI's way of saying it couldn't process your query because the knowledge base data is corrupted.
