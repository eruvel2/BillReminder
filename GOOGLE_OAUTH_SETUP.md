# Google OAuth Setup Guide

## Understanding Google OAuth Tokens

The Bill Reminder System uses Google OAuth 2.0 for Gmail and Calendar access. You need THREE things:

### 1. Client ID and Client Secret (Manual Setup)
These you get from Google Cloud Console.

### 2. Refresh Token (Auto-Generated)
**You DON'T manually create this!** It's generated automatically when you first authenticate.

## Step-by-Step Setup

### Step 1: Get Client ID and Client Secret

1. **Go to Google Cloud Console:**
   - Visit: https://console.cloud.google.com/

2. **Create a Project (if you don't have one):**
   - Click "Select a project" → "New Project"
   - Name it "Bill Reminder" or similar
   - Click "Create"

3. **Enable Required APIs:**
   - Go to "APIs & Services" → "Library"
   - Search and enable:
     - **Gmail API**
     - **Google Calendar API**
     - **Google AI Generative Language API** (for Gemini)

4. **Create OAuth 2.0 Credentials:**
   - Go to "APIs & Services" → "Credentials"
   - Click "Create Credentials" → "OAuth client ID"
   - If prompted, configure OAuth consent screen:
     - User Type: **External** (for personal use)
     - App name: "Bill Reminder"
     - User support email: Your email
     - Developer contact: Your email
     - Scopes: Add Gmail and Calendar scopes
     - Test users: Add your email
     - Save and continue

5. **Create OAuth Client:**
   - Application type: **Desktop app**
   - Name: "Bill Reminder Desktop"
   - Click "Create"

6. **Download Credentials:**
   - Click the download button (⬇️) next to your OAuth client
   - Save as `credentials.json` in project root: `c:\Workspace\BillReminder\credentials.json`

7. **Get Your Values:**
   - Open the downloaded `credentials.json`
   - Find `client_id` and `client_secret`
   - Copy these to your `.env` file

### Step 2: Configure .env File

Your `.env` file should look like this:

```bash
# Google OAuth (from credentials.json)
GOOGLE_CLIENT_ID=327670429132-vk8p46s87ae91c04mn1lumcvnnhhvd18.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=GOCSPX-xxxxxxxxxxxxxxxxxxxxx

# Google AI API Key (separate from OAuth)
GOOGLE_AI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# DO NOT SET GOOGLE_REFRESH_TOKEN MANUALLY!
# It will be auto-generated on first run

# PostgreSQL Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=bill_reminder
DB_USER=postgres
DB_PASSWORD=your_password_here

# QuickBooks (comma-separated for multiple files)
QUICKBOOKS_COMPANY_FILES=C:\Path\To\Company.qbw

# Notification Email
NOTIFICATION_EMAIL=er1278@gmail.com

# Application Settings
EMAIL_CHECK_FROM_DATE=2026-01-01T00:00:00
SCHEDULER_EMAIL_CHECK_HOURS=24
SCHEDULER_QB_CHECK_HOURS=24
```

### Step 3: Get Google AI API Key (for Gemini)

This is SEPARATE from OAuth:

1. **Go to Google AI Studio:**
   - Visit: https://aistudio.google.com/app/apikey

2. **Create API Key:**
   - Click "Create API Key"
   - Select your project (or create new)
   - Copy the API key

3. **Add to .env:**
   ```bash
   GOOGLE_AI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

### Step 4: First Run - Generate Refresh Token

The refresh token is generated automatically:

1. **Ensure you have:**
   - ✅ `credentials.json` in project root
   - ✅ `GOOGLE_CLIENT_ID` in `.env`
   - ✅ `GOOGLE_CLIENT_SECRET` in `.env`
   - ✅ `GOOGLE_AI_API_KEY` in `.env`

2. **Run the initialization:**
   ```bash
   python main.py init
   ```

3. **OAuth Flow Will Start:**
   - A browser window will open
   - Sign in with your Google account
   - Grant permissions for Gmail and Calendar
   - You'll see "The authentication flow has completed"

4. **Token Saved Automatically:**
   - A `token.json` file is created in project root
   - This contains your refresh token
   - The system will use this for future authentication
   - **Never commit `token.json` to git!** (already in .gitignore)

### Step 5: Verify Setup

```bash
# Test email scanning
python main.py scan

# Test QuickBooks (ensure QB is running with company file open)
python main.py check

# Run full workflow
python main.py run
```

## Important Notes

### About Refresh Tokens

- **DO NOT** manually set `GOOGLE_REFRESH_TOKEN` in `.env`
- The refresh token is stored in `token.json`
- It's automatically refreshed when needed
- If authentication fails, delete `token.json` and run `python main.py scan` again

### Security

Files that should NEVER be committed to git:
- ✅ `.env` (already in .gitignore)
- ✅ `token.json` (already in .gitignore)
- ✅ `credentials.json` (add to .gitignore if not already)

### Troubleshooting

**"Configuration errors found"**
- Check all required fields in `.env`
- Ensure no typos in API keys

**"Error connecting to Gmail"**
- Delete `token.json`
- Run `python main.py scan` to re-authenticate
- Check Gmail API is enabled in Google Cloud Console

**"Invalid client"**
- Verify `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` match `credentials.json`
- Ensure OAuth consent screen is configured

**"Access denied"**
- Add your email as a test user in OAuth consent screen
- Grant all requested permissions during OAuth flow

## Summary

**What you need to do manually:**
1. ✅ Get Client ID and Secret from Google Cloud Console
2. ✅ Get AI API Key from Google AI Studio
3. ✅ Download `credentials.json`
4. ✅ Fill in `.env` file
5. ✅ Run `python main.py init`

**What happens automatically:**
1. ✅ Browser opens for OAuth
2. ✅ You grant permissions
3. ✅ `token.json` is created with refresh token
4. ✅ System uses refresh token for future API calls
