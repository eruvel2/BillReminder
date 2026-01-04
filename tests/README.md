# Test Suite

This directory contains comprehensive unit tests for the Bill Reminder System.

## Test Coverage

### Test Modules

1. **test_state.py** - State management tests
   - State persistence
   - Last scan date tracking
   - Reset functionality
   - Error handling

2. **test_email_parser.py** - Email parsing utilities tests
   - Bill detection (mocked Gemini AI)
   - Bill detail extraction
   - Payment confirmation detection
   - HTML cleaning

3. **test_quickbooks_agent.py** - QuickBooks integration tests
   - Multi-company file support
   - Connection management
   - Payment search across files
   - Mocked COM interface

4. **test_orchestrator.py** - Orchestrator workflow tests
   - Common payment processing method
   - New bill processing
   - Payment confirmation checking
   - Mocked agents and database

5. **test_config.py** - Configuration tests
   - Multi-company file parsing
   - Notification email configuration
   - Validation logic

## Running Tests

### Using pytest (recommended)

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest -v tests/

# Run specific test file
pytest tests/test_state.py

# Run with coverage report
pytest --cov=. tests/
```

### Using unittest

```bash
# Run all tests
python tests/run_tests.py

# Run specific test file
python -m unittest tests.test_state
```

### Using IDE (Antigravity/VS Code/PyCharm)

**Important**: Don't run `run_tests.py` directly in the IDE - it's a test runner script, not a test file.

**To run tests in the IDE:**

1. **Right-click on the `tests` folder** (not `run_tests.py`)
2. Select "Run Tests" or "Debug Tests"
3. The IDE will discover all test files matching `test_*.py`

**Or run individual test files:**

1. Open a test file (e.g., `test_state.py`)
2. Right-click in the editor
3. Select "Run Tests in File" or "Debug Tests in File"

**Configuration:**
- The `pytest.ini` file configures test discovery
- Tests are automatically discovered in the `tests/` directory
- Test files must start with `test_`
- Test classes must start with `Test`
- Test functions must start with `test_`

## Mocking Strategy

All external dependencies are mocked to ensure tests run independently:

- **Gemini AI API** - Mocked with `unittest.mock.patch`
- **Gmail API** - Mocked service objects
- **QuickBooks COM** - Mocked `win32com.client.Dispatch`
- **Database** - Mocked SQLAlchemy sessions
- **File I/O** - Mocked for state persistence

## Test Data

Tests use realistic but synthetic data:
- Vendor names: "Electric Company", "Test Vendor"
- Amounts: $100.00, $150.00
- Dates: January 2026
- Confirmation numbers: "CONF123456", "1234"

## Adding New Tests

When adding new features:

1. Create test file: `tests/test_<module_name>.py`
2. Import module and mock dependencies
3. Create test class inheriting from `unittest.TestCase`
4. Add test methods with descriptive names
5. Use mocks for external services
6. Run tests to verify

## CI/CD Integration

To integrate with CI/CD:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: |
    pip install -r requirements.txt
    pytest tests/ --cov=. --cov-report=xml
```
