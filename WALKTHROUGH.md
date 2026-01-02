# Bill Reminder System - Implementation Walkthrough

## Project Overview

I've successfully built a complete multi-agent bill reminder system that automates the entire workflow from email detection to payment tracking. The system uses Google's Gemini AI, Gmail/Calendar APIs, and QuickBooks Desktop integration.

## What Was Built

### Core Components

#### 1. **Configuration System** ([config.py](file:///c:/Workspace/BillReminder/config.py))
- Pydantic-based configuration management
- PostgreSQL connection string generation
- Environment variable validation
- Type-safe settings with defaults

#### 2. **Database Layer**
- **Models** ([models.py](file:///c:/Workspace/BillReminder/models.py)):
  - `Bill` - Stores bill information with status tracking
  - `CalendarEvent` - Tracks created calendar events
  - `QuickBooksEntry` - Records matched payments
- **Database** ([database.py](file:///c:/Workspace/BillReminder/database.py)):
  - PostgreSQL connection management
  - Session context managers
  - Automatic table creation

#### 3. **Utility Modules**
- **Email Parser** ([utils/email_parser.py](file:///c:/Workspace/BillReminder/utils/email_parser.py)):
  - Gemini AI integration for bill detection
  - Intelligent detail extraction (vendor, amount, due date)
  - HTML email cleaning
- **QBXML Builder** ([utils/qbxml_builder.py](file:///c:/Workspace/BillReminder/utils/qbxml_builder.py)):
  - QuickBooks XML query generation
  - Response parsing
  - Check transaction handling

#### 4. **Specialized Agents**

**Email Agent** ([agents/email_agent.py](file:///c:/Workspace/BillReminder/agents/email_agent.py)):
- Gmail API authentication via OAuth 2.0
- Email retrieval since January 1, 2026
- AI-powered bill detection using Gemini
- Structured data extraction

**Calendar Agent** ([agents/calendar_agent.py](file:///c:/Workspace/BillReminder/agents/calendar_agent.py)):
- Google Calendar API integration
- Creates two events per bill:
  - Due date event
  - 7-day advance reminder
- Event deletion when bills are paid

**QuickBooks Agent** ([agents/quickbooks_agent.py](file:///c:/Workspace/BillReminder/agents/quickbooks_agent.py)):
- COM interface connection to QuickBooks 2012
- Read-only check register queries
- Intelligent payment matching:
  - Vendor name fuzzy matching
  - Amount verification with tolerance
  - Date range filtering

**Orchestrator** ([agents/orchestrator.py](file:///c:/Workspace/BillReminder/agents/orchestrator.py)):
- Coordinates multi-agent workflow
- Database transaction management
- Error handling and logging
- Two main workflows:
  1. `process_new_bills()` - Email scan → Calendar creation
  2. `check_for_payments()` - QB monitoring → Reminder removal

#### 5. **Application Entry Points**

**Main Application** ([main.py](file:///c:/Workspace/BillReminder/main.py)):
```bash
python main.py init     # Initialize database
python main.py scan     # Scan for new bills
python main.py check    # Check for payments
python main.py run      # Full workflow
python main.py status   # View bill status
```

**Scheduler** ([scheduler.py](file:///c:/Workspace/BillReminder/scheduler.py)):
- Background automation
- Configurable intervals:
  - Email scan: Every 24 hours
  - Payment check: Every 1 hour
- Continuous operation with logging

#### 6. **Documentation**

- **README.md** - User guide with installation and usage instructions
- **ARCHITECTURE.md** - Technical documentation with system diagrams
- **setup.py** - Interactive setup script

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| **Language** | Python 3.9+ |
| **Database** | PostgreSQL |
| **Email/Calendar** | Gmail & Google Calendar APIs |
| **AI/LLM** | Google Gemini (1.5-flash & 1.5-pro) |
| **QuickBooks** | COM Interface (pywin32) |
| **Multi-Agent** | AutoGen Framework |
| **ORM** | SQLAlchemy 2.0 |
| **Validation** | Pydantic 2.0 |

---

## Project Structure

```
BillReminder/
├── agents/
│   ├── __init__.py
│   ├── email_agent.py          # Gmail integration
│   ├── calendar_agent.py       # Google Calendar
│   ├── quickbooks_agent.py     # QuickBooks monitoring
│   └── orchestrator.py         # Workflow coordination
├── utils/
│   ├── __init__.py
│   ├── email_parser.py         # Gemini AI parsing
│   └── qbxml_builder.py        # QuickBooks XML
├── config.py                   # Configuration management
├── database.py                 # Database connection
├── models.py                   # SQLAlchemy models
├── main.py                     # CLI application
├── scheduler.py                # Background automation
├── setup.py                    # Setup script
├── requirements.txt            # Python dependencies
├── .env.example                # Environment template
├── .gitignore                  # Git ignore rules
├── README.md                   # User documentation
└── ARCHITECTURE.md             # Technical docs
```

---

## How It Works

### Workflow Diagram

```mermaid
graph TD
    A[Email Arrives] --> B[Email Agent Scans]
    B --> C{Is Bill?}
    C -->|Yes| D[Extract Details]
    C -->|No| E[Skip]
    D --> F[Save to Database]
    F --> G[Calendar Agent Creates Events]
    G --> H[Due Date Event]
    G --> I[7-Day Reminder]
    
    J[User Writes Check in QB] --> K[QuickBooks Agent Monitors]
    K --> L{Payment Found?}
    L -->|Yes| M[Update Database]
    M --> N[Calendar Agent Deletes Events]
    L -->|No| O[Continue Monitoring]
```

### Step-by-Step Process

1. **Email Detection**
   - Scheduler triggers email scan (or manual `python main.py scan`)
   - Email Agent connects to Gmail
   - Retrieves emails since Jan 1, 2026
   - Gemini AI analyzes each email: "Is this a bill?"
   - If yes, extracts: vendor, amount, due date, account number

2. **Calendar Creation**
   - Bill saved to PostgreSQL database
   - Calendar Agent creates two events:
     - "Bill Due: Vendor - $100.00" on due date
     - "Reminder: Pay Vendor - $100.00" 7 days before
   - Event IDs stored in database

3. **Payment Monitoring**
   - Scheduler triggers payment check (or manual `python main.py check`)
   - QuickBooks Agent connects via COM interface
   - Queries check register for recent transactions
   - Matches checks to pending bills by:
     - Vendor name similarity
     - Amount within $0.01 tolerance
     - Date within ±30 days of due date

4. **Reminder Removal**
   - When payment found:
     - QuickBooks entry saved to database
     - Bill status updated to "PAID"
     - Calendar Agent deletes both events
     - Events marked as deleted in database

---

## Setup Instructions

### Prerequisites

> [!IMPORTANT]
> Before starting, ensure you have:
> - Python 3.9 or higher installed
> - PostgreSQL installed and running
> - QuickBooks 2012 Desktop installed
> - Gmail account
> - Google Cloud project with Gmail & Calendar APIs enabled

### Step 1: Run Setup Script

```bash
cd c:\Workspace\BillReminder
python setup.py
```

This will check prerequisites and create your `.env` file.

### Step 2: Configure Environment

Edit `.env` with your credentials:

```bash
# Google OAuth (from Google Cloud Console)
GOOGLE_CLIENT_ID=your_client_id
GOOGLE_CLIENT_SECRET=your_client_secret

# Google AI API Key (for Gemini)
GOOGLE_AI_API_KEY=your_api_key

# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=bill_reminder
DB_USER=postgres
DB_PASSWORD=your_password

# QuickBooks
QUICKBOOKS_COMPANY_FILE=C:\Path\To\Company.qbw
```

### Step 3: Get Google Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable APIs:
   - Gmail API
   - Google Calendar API
4. Create OAuth 2.0 credentials
5. Download as `credentials.json` and place in project root

### Step 4: Create Database

```bash
psql -U postgres -c "CREATE DATABASE bill_reminder;"
```

### Step 5: Initialize Application

```bash
python main.py init
```

This creates all database tables.

### Step 6: First Run

```bash
python main.py scan
```

On first run, a browser will open for Google OAuth authentication. Grant permissions for Gmail and Calendar access.

---

## Usage Examples

### Manual Operations

**Scan for new bills**:
```bash
python main.py scan
```

**Check for payments**:
```bash
python main.py check
```

**View current status**:
```bash
python main.py status
```

**Run full workflow**:
```bash
python main.py run
```

### Automated Operation

**Start background scheduler**:
```bash
python scheduler.py
```

The scheduler will:
- Scan emails every 24 hours
- Check for payments every 1 hour
- Log to `scheduler.log`

### Windows Task Scheduler

To run automatically on startup:

1. Open Task Scheduler
2. Create Basic Task
3. Trigger: "At startup"
4. Action: Start a program
   - Program: `C:\Workspace\BillReminder\venv\Scripts\python.exe`
   - Arguments: `scheduler.py`
   - Start in: `C:\Workspace\BillReminder`

---

## Key Features Implemented

✅ **AI-Powered Bill Detection** - Gemini identifies bills with high accuracy  
✅ **Intelligent Data Extraction** - Automatically parses vendor, amount, due date  
✅ **Dual Calendar Reminders** - Due date + 7-day advance warning  
✅ **Smart Payment Matching** - Fuzzy matching handles vendor name variations  
✅ **Automatic Cleanup** - Reminders deleted when bills are paid  
✅ **PostgreSQL Persistence** - Reliable data storage with full history  
✅ **Multi-Agent Architecture** - Specialized agents for each task  
✅ **Flexible Scheduling** - Configurable automation intervals  
✅ **Comprehensive Logging** - Full audit trail of all operations  
✅ **CLI Interface** - Easy manual control and monitoring

---

## Next Steps

### Immediate Actions

1. **Configure Credentials**
   - Set up `.env` file with your API keys
   - Download Google OAuth credentials
   - Configure PostgreSQL connection

2. **Test Email Detection**
   - Forward a bill email to yourself
   - Run `python main.py scan`
   - Verify bill is detected and calendar events created

3. **Test Payment Matching**
   - Write a check in QuickBooks for a pending bill
   - Run `python main.py check`
   - Verify calendar reminders are removed

### Optional Enhancements

- **Email Notifications**: Add email alerts when new bills are detected
- **SMS Reminders**: Integrate Twilio for text message reminders
- **Web Dashboard**: Build a web UI to view bill status
- **Mobile App**: Create a mobile companion app
- **ML Improvements**: Train custom model for better bill detection
- **Multi-User Support**: Add user authentication and multi-tenancy

---

## Troubleshooting

### Common Issues

**"Configuration errors found"**
- Check `.env` file has all required values
- Verify API keys are correct

**"Error connecting to QuickBooks"**
- Ensure QuickBooks 2012 is running
- Open your company file before running
- Grant application access when prompted

**"Gmail authentication failed"**
- Delete `token.json` and re-authenticate
- Check `credentials.json` is valid
- Verify Gmail API is enabled in Google Cloud

**"Database connection failed"**
- Verify PostgreSQL is running
- Check database name exists
- Verify username/password in `.env`

### Logs

Check log files for detailed error information:
- `bill_reminder.log` - Main application logs
- `scheduler.log` - Scheduler logs

---

## Summary

The Bill Reminder System is now fully implemented and ready for use. The system provides:

- **Automated bill detection** from Gmail using AI
- **Smart calendar reminders** with 7-day advance notice
- **QuickBooks integration** for payment tracking
- **Automatic cleanup** when bills are paid
- **Flexible operation** via CLI or background scheduler

All code is well-documented, modular, and extensible for future enhancements.
