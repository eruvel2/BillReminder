# IDE Test Configuration Guide

## Problem
Tests run successfully from CLI but Antigravity IDE cannot discover them.

## Solution Steps

### Step 1: Verify Project Structure
Your project should have this structure:
```
BillReminder/
├── __init__.py          ← Makes project a Python package
├── pytest.ini           ← Pytest configuration
├── pyproject.toml       ← Modern Python project config
├── tests/
│   ├── __init__.py
│   ├── conftest.py      ← Pytest setup (handles imports)
│   ├── test_state.py
│   ├── test_config.py
│   └── ...
```

All these files have been created ✅

### Step 2: Configure Antigravity IDE

#### Option A: Use Python Debug Configuration

1. **Create a Debug Configuration:**
   - Click "Run" → "Edit Configurations" (or similar in Antigravity)
   - Add new "Python" configuration
   - Set the following:
     - **Name:** `Debug Tests`
     - **Module name:** `pytest` (not script path!)
     - **Parameters:** `tests/test_state.py -v -s`
     - **Working directory:** `c:\Workspace\BillReminder`
     - **Python interpreter:** Your project Python (with requirements installed)

2. **Set Breakpoints:**
   - Open any test file (e.g., `test_state.py`)
   - Click in the gutter next to line numbers to set breakpoints
   - Run your debug configuration

3. **Debug a Specific Test:**
   - Parameters: `tests/test_state.py::TestStateManager::test_initial_state_empty -v -s`

#### Option B: Use unittest Instead of pytest

If Antigravity only supports unittest natively:

1. **Right-click on a test file** (e.g., `test_state.py`)
2. **Select "Run 'Unittests in test_state.py'"**
3. The IDE should recognize unittest.TestCase classes

### Step 3: Verify Python Interpreter

1. **Check IDE is using correct Python:**
   - Go to IDE settings/preferences
   - Find "Python Interpreter" settings
   - Ensure it points to: `C:\Python313\python.exe` (or your venv)
   - Verify all packages from `requirements.txt` are installed

2. **Install packages if needed:**
   ```bash
   pip install -r requirements.txt
   ```

### Step 4: Enable Test Discovery

#### For pytest in IDE:
1. Open IDE Settings
2. Search for "Testing" or "Python Testing"
3. Enable "pytest"
4. Disable "unittest" (if both can't be enabled)
5. Set test directory to: `tests`
6. Apply and restart IDE

#### For unittest in IDE:
1. Open IDE Settings
2. Enable "unittest"  
3. Set test directory pattern: `test_*.py`
4. Apply and restart IDE

### Step 5: Manual Debug Workaround

If IDE discovery still fails, debug manually:

1. **Add this to the bottom of any test file:**
   ```python
   if __name__ == '__main__':
       unittest.main()
   ```

2. **Right-click the test file** → "Debug 'test_state.py'"
3. This runs the file directly with unittest

### Step 6: Use IDE Terminal for Debugging

As a last resort, use the IDE's integrated terminal with pdb:

1. **Add breakpoint in code:**
   ```python
   def test_initial_state_empty(self):
       import pdb; pdb.set_trace()  # Breakpoint here
       last_scan = self.state_manager.get_last_email_scan()
       self.assertIsNone(last_scan)
   ```

2. **Run in terminal:**
   ```bash
   python -m pytest tests/test_state.py -v -s
   ```

3. **Debug commands:**
   - `n` - next line
   - `s` - step into
   - `c` - continue
   - `p variable_name` - print variable
   - `l` - list code around current line
   - `q` - quit debugger

## Verification

Test that everything works:

```bash
# From project root
cd c:\Workspace\BillReminder

# Run single test
python -m pytest tests/test_state.py::TestStateManager::test_initial_state_empty -v -s

# Should show:
# Test configuration loaded. Project root: C:\Workspace\BillReminder
# Python path: [...]
# PASSED
```

## Common IDE Issues

### Issue: "No module named 'state'"
**Solution:** The `conftest.py` should handle this. Verify:
- `conftest.py` exists in `tests/` folder
- It contains the sys.path.insert code
- You're running from project root

### Issue: "No tests discovered"
**Solution:** 
- Ensure test files start with `test_`
- Ensure test classes start with `Test`
- Ensure test methods start with `test_`
- Restart IDE after configuration changes

### Issue: IDE uses wrong Python version
**Solution:**
- Check IDE Python interpreter settings
- Point to correct Python with packages installed
- May need to create a virtual environment

## IDE-Specific Notes

### Antigravity IDE
- May require restart after changing test configuration
- Check if it has a "Test Explorer" panel
- Look for test icons in the gutter (next to line numbers)

### VS Code
- Install "Python" extension
- Use Testing sidebar panel
- Configure in `.vscode/settings.json`

### PyCharm
- Right-click `tests` folder → "Mark Directory as" → "Test Sources Root"
- Configure test runner in Settings → Tools → Python Integrated Tools
