# Bill Reminder System

An intelligent multi-agent system that automatically processes bill emails, schedules calendar reminders, and monitors QuickBooks for payments.

## Features

- 🔍 **Automatic Bill Detection**: Scans Gmail for bill emails using AI
- 📅 **Smart Reminders**: Creates calendar events on due date and 7 days before
- 💰 **QuickBooks Integration**: Monitors check register for bill payments
- 🤖 **Multi-Agent Architecture**: Uses AutoGen framework for agent coordination
- 🧠 **AI-Powered**: Leverages Google Gemini for intelligent email parsing

## Prerequisites

- Python 3.9 or higher
- PostgreSQL database installed and running
- QuickBooks 2012 Desktop installed on Windows
- Gmail account
- Google Calendar
- Google AI API key (Gemini)

## Installation

1. **Clone or navigate to the project directory**:
   ```bash
   cd c:\Workspace\BillReminder
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up PostgreSQL database**:
   ```sql
   CREATE DATABASE bill_reminder;
   ```

5. **Configure environment variables**:
   - Copy `.env.example` to `.env`
   - Fill in your credentials:
     - Google OAuth credentials
     - Google AI API key
     - PostgreSQL connection details
     - QuickBooks company file path

6. **Set up Google OAuth**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing
   - Enable Gmail API and Google Calendar API
   - Create OAuth 2.0 credentials
   - Download credentials and save as `credentials.json` in the project directory

7. **Initialize the application**:
   ```bash
   python main.py init
   ```

## Usage

### Manual Commands

**Scan for new bills**:
```bash
python main.py scan
```

**Check for payments in QuickBooks**:
```bash
python main.py check
```

**Run full workflow** (scan + check):
```bash
python main.py run
```

**View status**:
```bash
python main.py status
```

### Automated Scheduling

Run the background scheduler to automatically process bills:

```bash
python scheduler.py
```

The scheduler will:
- Scan for new bills every 24 hours (configurable)
- Check for payments every 1 hour (configurable)

### Windows Task Scheduler

To run automatically on system startup:

1. Open Task Scheduler
2. Create a new task
3. Set trigger to "At startup"
4. Set action to run: `C:\Workspace\BillReminder\venv\Scripts\python.exe C:\Workspace\BillReminder\scheduler.py`
5. Set working directory to: `C:\Workspace\BillReminder`

## How It Works

### Workflow

1. **Email Scanning**:
   - Connects to Gmail API
   - Retrieves emails since January 1, 2026
   - Uses Gemini AI to identify bill emails
   - Extracts vendor, amount, due date, and other details

2. **Calendar Management**:
   - Creates two calendar events per bill:
     - One on the due date
     - One reminder 7 days before
   - Stores event IDs in database

3. **Payment Monitoring**:
   - Connects to QuickBooks Desktop via COM interface
   - Queries check register for new entries
   - Matches checks to pending bills by vendor and amount
   - When match found:
     - Deletes calendar reminders
     - Marks bill as paid in database

### Multi-Agent Architecture

The system uses specialized agents:

- **Email Agent**: Gmail integration and bill detection
- **Calendar Agent**: Google Calendar event management
- **QuickBooks Agent**: QuickBooks Desktop monitoring
- **Orchestrator**: Coordinates workflow between agents

## Configuration

Edit `.env` to customize:

```bash
# Email scanning start date
EMAIL_CHECK_FROM_DATE=2026-01-01T00:00:00  # ISO format with time: YYYY-MM-DDTHH:MM:SS

# Scheduler intervals (in hours)
SCHEDULER_EMAIL_CHECK_HOURS=24
SCHEDULER_QB_CHECK_HOURS=1

# Database settings
DB_HOST=localhost
DB_PORT=5432
DB_NAME=bill_reminder
DB_USER=postgres
DB_PASSWORD=your_password
```

## Troubleshooting

### QuickBooks Connection Issues

- Ensure QuickBooks 2012 is running
- Open your company file before running the application
- Grant permission when QuickBooks prompts for application access

### Gmail Authentication

- On first run, a browser window will open for OAuth
- Grant permissions to read Gmail and manage Calendar
- Token is saved to `token.json` for future use

### Database Errors

- Verify PostgreSQL is running: `pg_ctl status`
- Check connection settings in `.env`
- Ensure database exists: `psql -l`

## Logs

- Application logs: `bill_reminder.log`
- Scheduler logs: `scheduler.log`

## Security Notes

- Never commit `.env` or `credentials.json` to version control
- Keep `token.json` secure (contains OAuth refresh token)
- Use strong PostgreSQL password
- Limit QuickBooks file access permissions

## License

ISC
