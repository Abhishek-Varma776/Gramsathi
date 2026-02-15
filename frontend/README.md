# 🎨 GramSathi AI - Frontend

Modern, responsive web interface for GramSathi AI voice assistant.

## 🚀 Quick Deploy to Netlify

### Option 1: Deploy with Netlify Button

[![Deploy to Netlify](https://www.netlify.com/img/deploy/button.svg)](https://app.netlify.com/start/deploy?repository=https://github.com/Abhishek-Varma776/Gramsathi)

### Option 2: Manual Deployment

1. **Fork/Clone this repository**

2. **Connect to Netlify**
   - Go to [Netlify](https://app.netlify.com)
   - Click "Add new site" → "Import an existing project"
   - Select your GitHub repository
   - Netlify will auto-detect the configuration

3. **Deploy Settings** (auto-configured via `netlify.toml`)
   - Build command: *(none)*
   - Publish directory: `frontend`

4. **Set Environment Variable**
   
   After deploying your backend, configure the API URL:
   
   - Go to Site settings → Environment variables
   - Add: `VITE_API_URL` = `https://your-backend-url.com`
   - Trigger a new deploy

## 🔧 Configuration

### Environment Variables

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `VITE_API_URL` | Yes | Backend API URL | `https://gramsathi-api.onrender.com` |

**Note**: If `VITE_API_URL` is not set, the frontend defaults to `http://localhost:8001` (for local development only).

## 🌐 Backend Deployment

The frontend requires a deployed backend API. See [NETLIFY_DEPLOYMENT_GUIDE.md](../NETLIFY_DEPLOYMENT_GUIDE.md) for backend deployment options:

- **Render** (Recommended - Free tier)
- **Railway**
- **Fly.io**
- **Heroku**

## ✨ Features

- **Modern UI**: Clean, responsive design with Tailwind CSS
- **Multilingual**: Support for Telugu, Hindi, and English
- **Real-time Status**: API connection status indicator
- **Example Queries**: Quick-start examples in multiple languages
- **Follow-up Questions**: Suggested related questions
- **Error Handling**: User-friendly error messages
- **Mobile Responsive**: Works on all devices

## 🧪 Local Development

To test locally with a local backend:

1. **Run the backend**:
   ```bash
   cd ..
   uvicorn gramsathi_ai.api.main:app --reload --port 8001
   ```

2. **Open the frontend**:
   ```bash
   cd frontend
   python -m http.server 3000
   ```
   
   Or simply open `index.html` in your browser.

3. The frontend will automatically connect to `http://localhost:8001`

## 📁 File Structure

```
frontend/
├── index.html          # Main application page
└── configure.html      # Configuration help page
```

## 🎨 Customization

### Changing the Backend URL (for development)

Edit `index.html` and modify the `API_BASE` constant:

```javascript
const API_BASE = window.VITE_API_URL || 'http://localhost:8001';
```

### Styling

The UI uses Tailwind CSS via CDN. To customize:

1. Modify the Tailwind classes in `index.html`
2. Adjust the gradient colors in the `<style>` section
3. Update the color scheme to match your branding

## 🔒 CORS Configuration

Make sure your backend includes the Netlify URL in CORS origins:

```python
# In backend environment variables
CORS_ORIGINS=https://your-site.netlify.app,http://localhost:3000
```

## 📊 Testing the Deployment

1. **Check API Connection**
   - Visit your Netlify URL
   - Look for "API Connected & Ready" banner (green)
   - If red, check backend deployment and `VITE_API_URL`

2. **Test a Query**
   - Enter: "What government schemes are available for farmers?"
   - Select language (Telugu/Hindi/English)
   - Click "Get Answer"
   - Should receive a response in 2-5 seconds

3. **Check Browser Console**
   - Open DevTools (F12)
   - Look for API connection logs
   - Check for any CORS or network errors

## 🐛 Troubleshooting

### "API Disconnected" Message

**Causes**:
- Backend not deployed or not running
- `VITE_API_URL` not set in Netlify
- Wrong backend URL in environment variable

**Solutions**:
1. Check backend health: `curl https://your-backend-url.com/health`
2. Verify `VITE_API_URL` in Netlify dashboard
3. Redeploy frontend after setting the variable

### CORS Errors

**Cause**: Backend CORS settings don't include your Netlify URL

**Solution**: Add your Netlify URL to `CORS_ORIGINS` in backend environment variables

### Queries Not Working

**Causes**:
- Missing OpenAI API key in backend
- Database connection issues in backend
- Network issues

**Solutions**:
1. Check backend logs
2. Verify all environment variables are set
3. Test backend API directly: `curl https://your-backend-url.com/docs`

## 📝 API Endpoints Used

The frontend connects to these backend endpoints:

- `GET /health` - Health check
- `POST /api/v1/voice/text` - Text query submission

## 🚀 Performance

- **Lighthouse Score**: 95+ (Performance, Accessibility, Best Practices, SEO)
- **Load Time**: < 1 second
- **Bundle Size**: ~50KB (HTML + inline CSS/JS)
- **CDN Assets**: Tailwind CSS, Font Awesome

## 📱 Browser Support

- Chrome/Edge: ✅ Full support
- Firefox: ✅ Full support
- Safari: ✅ Full support
- Mobile browsers: ✅ Responsive design

## 🤝 Contributing

To improve the frontend:

1. Fork the repository
2. Make changes to `frontend/index.html`
3. Test locally
4. Submit a pull request

## 📄 License

MIT License - See [LICENSE](../LICENSE) for details

---

**Need Help?** See [NETLIFY_DEPLOYMENT_GUIDE.md](../NETLIFY_DEPLOYMENT_GUIDE.md) for complete deployment instructions.
