# Quick Start Guide

## Local Development

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the app:**
   ```bash
   python app.py
   ```
   Or use the startup script:
   ```bash
   ./run.sh
   ```

3. **Open in browser:**
   - Navigate to http://localhost:800
   - Use Chrome or Edge for best voice recognition support

## Optional: Enable LLM Features

For better expense extraction from natural language:

1. Get a free OpenAI API key: https://platform.openai.com/
2. Set environment variable:
   ```bash
   export OPENAI_API_KEY="your-key-here"
   ```
3. Install OpenAI package:
   ```bash
   pip install openai
   ```

## Usage Example

1. **Add members:** Type names and press Enter
   - Example: "Abhijith", "Naina", "Shyam"

2. **Record expense via voice:**
   - Click the microphone button
   - Say: "Abhijith owes Naina 50 dollars and Naina owes Shyam 57 dollars"
   - Click stop, then "Process Expense"

3. **View results:**
   - See all balances in the table
   - See simplified transactions below

## AWS Deployment

### Minimum Requirements:
- 1GB RAM
- Python 3.8+

### Quick Deploy:
1. Upload all files to your server
2. Install dependencies: `pip install -r requirements.txt`
3. Run with gunicorn: `gunicorn app:app --bind 0.0.0.0:80`

For production, use a process manager like systemd or supervisor.
