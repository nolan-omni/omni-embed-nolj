# Omni Embed Application

Simple Python Flask application to embed Omni dashboards in your own applications.

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and add your Omni embed secret:

```bash
cp .env.example .env
```

Edit `.env` and set:
- `OMNI_ORG=nolj` (your Omni organization)
- `OMNI_EMBED_SECRET=your_secret_key_here` (get from Settings → Embed → Admin in Omni)

### 3. Run Locally

```bash
python app.py
```

Visit http://localhost:5000

## Deployment Options

### Option 1: Render (Easiest - Free Tier Available)

1. Push to GitHub
2. Go to [render.com](https://render.com)
3. Create new Web Service
4. Connect your GitHub repo
5. Settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Environment Variables**: Add `OMNI_ORG` and `OMNI_EMBED_SECRET`

### Option 2: PythonAnywhere (Free Tier Available)

1. Upload files via web interface or git
2. Create web app
3. Set source code path
4. Add environment variables in web app settings
5. Reload web app

### Option 3: Heroku

1. Install Heroku CLI
2. Create `Procfile`:
   ```
   web: gunicorn app:app
   ```
3. Deploy:
   ```bash
   heroku create your-app-name
   heroku config:set OMNI_ORG=nolj
   heroku config:set OMNI_EMBED_SECRET=your_secret
   git push heroku main
   ```

### Option 4: Railway

1. Connect GitHub repo
2. Add environment variables
3. Deploy automatically

### Option 5: Local with ngrok (for testing)

```bash
# Terminal 1
python app.py

# Terminal 2
ngrok http 5000
```

## API Usage

### Generate Embed URL

```bash
POST /api/embed-url
Content-Type: application/json

{
  "externalId": "user123",
  "name": "John Doe",
  "dashboardId": "4cea55ad",
  "theme": "light",
  "prefersDark": false
}
```

Response:
```json
{
  "embedUrl": "https://nolj.embed-omniapp.co/embed/login?...",
  "contentPath": "/dashboards/4cea55ad",
  "externalId": "user123",
  "name": "John Doe"
}
```

## How It Works

1. User enters their ID and name in the web interface
2. Frontend calls `/api/embed-url` with user info
3. Backend generates a signed URL using HMAC SHA-256
4. Frontend loads the signed URL in an iframe
5. Omni authenticates the user and displays the dashboard

## Security Notes

- **Never expose your `OMNI_EMBED_SECRET`** in client-side code
- Always generate signed URLs server-side
- The secret key should only be in your `.env` file (not committed to git)

## Troubleshooting

- **"OMNI_EMBED_SECRET not configured"**: Make sure your `.env` file exists and has the secret key
- **Dashboard not loading**: Check browser console for errors, verify the secret key is correct
- **CORS errors**: The iframe should handle this automatically, but check that your Omni instance allows embedding

## Resources

- [Omni Embed Documentation](https://docs.omni.co/embed)
- [Dashboard URL](https://nolj.omniapp.co/dashboards/4cea55ad)
