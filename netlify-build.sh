#!/bin/bash

# Netlify Build Script
# This script injects environment variables into the frontend at build time

echo "🚀 GramSathi AI - Netlify Build Script"
echo "========================================"

# Check if VITE_API_URL is set
if [ -z "$VITE_API_URL" ]; then
    echo "⚠️  WARNING: VITE_API_URL is not set!"
    echo "📝 The frontend will default to http://localhost:8001"
    echo "💡 Set VITE_API_URL in Netlify dashboard: Site settings → Environment variables"
    echo ""
    echo "Example: VITE_API_URL=https://your-backend.onrender.com"
    echo ""
else
    echo "✅ VITE_API_URL is set: $VITE_API_URL"
    
    # Inject the API URL into the HTML file
    if [ -f "frontend/index.html" ]; then
        echo "📝 Injecting API URL into index.html..."
        
        # Create a backup
        cp frontend/index.html frontend/index.html.bak
        
        # Inject the environment variable as a script tag before the main script
        sed -i "s|const API_BASE = window.VITE_API_URL \|\| 'http://localhost:8001';|const API_BASE = '$VITE_API_URL';|g" frontend/index.html
        
        echo "✅ API URL injected successfully!"
    else
        echo "❌ Error: frontend/index.html not found!"
        exit 1
    fi
fi

echo ""
echo "📦 Build completed!"
echo "🌐 Frontend will be deployed from: frontend/"
echo ""

# Health check instructions
if [ -n "$VITE_API_URL" ]; then
    echo "🔍 After deployment, verify:"
    echo "   1. Frontend: https://your-site.netlify.app"
    echo "   2. Backend health: $VITE_API_URL/health"
    echo "   3. API docs: $VITE_API_URL/docs"
fi
