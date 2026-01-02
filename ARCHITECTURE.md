# Bill Reminder System - Architecture

## Overview

The Bill Reminder System is a multi-agent application that automates the process of tracking bills from email, scheduling reminders, and monitoring payments in QuickBooks.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Orchestrator Agent                       │
│              (Coordinates workflow via AutoGen)              │
└────────────┬──────────────┬──────────────┬──────────────────┘
             │              │              │
    ┌────────▼───────┐ ┌───▼──────────┐ ┌─▼──────────────────┐
    │  Email Agent   │ │Calendar Agent│ │ QuickBooks Agent   │
    │   (Gmail API)  │ │(GCal API)    │ │   (COM Interface)  │
    └────────┬───────┘ └───┬──────────┘ └─┬──────────────────┘
             │             │               │
    ┌────────▼─────────────▼───────────────▼──────────────────┐
    │              PostgreSQL Database                         │
    │  (Bills, Calendar Events, QuickBooks Entries)            │
    └──────────────────────────────────────────────────────────┘
```

## Components

### 1. Email Agent (`agents/email_agent.py`)

**Responsibilities**:
- Authenticate with Gmail API using OAuth 2.0
- Query emails received since configured date
- Extract email content (subject, body, metadata)
- Use Gemini AI to identify bill emails
- Parse bill details (vendor, amount, due date)

**Key Methods**:
- `authenticate()`: OAuth flow for Gmail access
- `get_emails_since(date)`: Retrieve emails from date range
- `scan_for_bills(date)`: Complete bill detection workflow

**Dependencies**:
- `google-api-python-client`: Gmail API
- `google-auth-oauthlib`: OAuth authentication
- `utils.email_parser`: Gemini AI integration

### 2. Calendar Agent (`agents/calendar_agent.py`)

**Responsibilities**:
- Authenticate with Google Calendar API
- Create all-day events for bill due dates
- Create reminder events 7 days before due date
- Delete events when bills are paid

**Key Methods**:
- `create_bill_reminders()`: Create both due date and reminder events
- `delete_bill_reminders()`: Remove calendar events

**Event Structure**:
```python
{
    'summary': 'Bill Due: Vendor - $100.00',
    'description': 'Payment due for Vendor',
    'start': {'date': '2026-01-15'},
    'reminders': {'popup': 60}  # 1 hour before
}
```

### 3. QuickBooks Agent (`agents/quickbooks_agent.py`)

**Responsibilities**:
- Connect to QuickBooks Desktop via COM interface
- Query check register using QBXML
- Match check entries to pending bills
- Extract payment details

**Key Methods**:
- `connect()`: Establish QB connection
- `query_checks()`: Retrieve check transactions
- `find_matching_payment()`: Match checks to bills

**Matching Logic**:
1. Search checks within ±30 days of due date
2. Match by vendor name (fuzzy matching)
3. Verify amount within tolerance ($0.01)
4. Fall back to amount-only matching if needed

### 4. Orchestrator (`agents/orchestrator.py`)

**Responsibilities**:
- Coordinate multi-agent workflow
- Manage database transactions
- Handle error recovery
- Log workflow progress

**Workflows**:

**New Bill Processing**:
```
1. Email Agent scans for bills
2. For each bill:
   a. Save to database
   b. Calendar Agent creates events
   c. Store event IDs
```

**Payment Detection**:
```
1. Query pending bills from database
2. For each bill:
   a. QuickBooks Agent searches for payment
   b. If found:
      - Save QB entry to database
      - Update bill status to PAID
      - Calendar Agent deletes reminders
```

## Data Models

### Bill
```python
{
    'id': int,
    'email_id': str,          # Gmail message ID
    'vendor_name': str,
    'amount': float,
    'due_date': datetime,
    'description': str,
    'account_number': str,
    'status': enum('pending', 'paid', 'cancelled'),
    'created_at': datetime,
    'updated_at': datetime
}
```

### CalendarEvent
```python
{
    'id': int,
    'bill_id': int,
    'event_id': str,          # Google Calendar event ID
    'event_type': str,        # 'due_date' or 'reminder'
    'event_date': datetime,
    'created_at': datetime,
    'deleted_at': datetime    # NULL if active
}
```

### QuickBooksEntry
```python
{
    'id': int,
    'bill_id': int,
    'check_number': str,
    'transaction_id': str,    # QB transaction ID
    'payee_name': str,
    'amount': float,
    'check_date': datetime,
    'matched_at': datetime
}
```

## AI Integration

### Gemini AI Usage

**Bill Detection**:
```python
prompt = """Analyze this email and determine if it is a bill.
Respond with ONLY "YES" or "NO"."""
```

**Detail Extraction**:
```python
prompt = """Extract bill details in this format:
VENDOR: [name]
AMOUNT: [number]
DUE_DATE: [YYYY-MM-DD]
ACCOUNT_NUMBER: [number or NONE]
DESCRIPTION: [text]"""
```

### Model Selection
- `gemini-1.5-flash`: Quick bill detection (yes/no)
- `gemini-1.5-pro`: Detailed extraction (structured data)

## Configuration Management

**Environment Variables** (`.env`):
- Google OAuth credentials
- Google AI API key
- PostgreSQL connection
- QuickBooks company file path
- Scheduler intervals

**Config Validation**:
- Pydantic models for type safety
- Startup validation of required settings
- Connection string generation

## Scheduling

### Manual Execution
```bash
python main.py scan   # Email scan only
python main.py check  # Payment check only
python main.py run    # Full workflow
```

### Automated Scheduler
```bash
python scheduler.py
```

**Schedule Configuration**:
- Email scan: Every 24 hours (configurable)
- Payment check: Every 1 hour (configurable)

### Windows Task Scheduler Integration
- Run on system startup
- Background service mode
- Automatic recovery on failure

## Error Handling

### Retry Logic
- Gmail API: Exponential backoff on rate limits
- QuickBooks: Reconnect on COM errors
- Database: Transaction rollback on errors

### Logging
- Structured logging to file and console
- Separate logs for main app and scheduler
- Error stack traces for debugging

## Security Considerations

### Credentials
- OAuth tokens stored in `token.json`
- Environment variables for secrets
- No hardcoded credentials

### Database
- Parameterized queries (SQLAlchemy ORM)
- Connection pooling with pre-ping
- Password-protected PostgreSQL

### QuickBooks
- Read-only access to check register
- No write operations
- User approval required for QB connection

## Extension Points

### Adding New Bill Sources
1. Create new agent in `agents/`
2. Implement `scan_for_bills()` method
3. Register with orchestrator

### Custom Matching Logic
- Override `QuickBooksAgent.find_matching_payment()`
- Implement custom fuzzy matching
- Add ML-based matching

### Additional Notifications
- Email notifications on new bills
- SMS reminders via Twilio
- Slack/Discord webhooks

## Performance Considerations

### Optimization Strategies
- Batch email processing
- Database connection pooling
- Lazy loading of QB connection
- Caching of Gemini responses

### Scalability
- PostgreSQL handles thousands of bills
- Gmail API quota: 1 billion requests/day
- Calendar API quota: 1 million requests/day
- QuickBooks: Limited by COM interface performance

## Testing Strategy

### Unit Tests
- Email parsing logic
- QBXML generation
- Database models

### Integration Tests
- Gmail API connection
- Calendar API operations
- QuickBooks queries

### End-to-End Tests
- Full workflow simulation
- Mock external services
- Database state verification
