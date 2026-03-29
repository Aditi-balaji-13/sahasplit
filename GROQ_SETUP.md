# Groq API Setup Guide

## Step 1: Get Your Groq API Key

1. Go to https://console.groq.com/
2. Sign up or log in to your Groq account
3. Navigate to **API Keys** section
4. Click **Create API Key**
5. Copy your API key (it will look like: `gsk_xxxxxxxxxxxxxxxxxxxxx`)

## Step 2: Install Groq Package

```bash
pip install groq
```

Or if you want to install all dependencies:

```bash
pip install -r requirements.txt
```

Then uncomment the groq line in `requirements.txt` and install:
```bash
pip install groq==0.4.1
```

## Step 3: Set Environment Variable

### On macOS/Linux:
```bash
export GROQ_API_KEY="your-api-key-here"
```

To make it permanent, add to your `~/.zshrc` or `~/.bashrc`:
```bash
echo 'export GROQ_API_KEY="your-api-key-here"' >> ~/.zshrc
source ~/.zshrc
```

### On Windows (Command Prompt):
```cmd
set GROQ_API_KEY=your-api-key-here
```

### On Windows (PowerShell):
```powershell
$env:GROQ_API_KEY="your-api-key-here"
```

### For Production/Server:
Create a `.env` file in the project directory:
```
GROQ_API_KEY=your-api-key-here
```

## Step 4: Restart Your Flask App

If your app is running, restart it:
```bash
# Stop the current app (Ctrl+C)
python app.py
```

## Step 5: Verify It's Working

1. Open http://localhost:800
2. Add some members
3. Try recording a voice expense
4. The app should now use Groq's LLM for expense extraction!

## Available Models on Groq

The code uses `llama-3.1-8b-instant` by default. You can change it in `app.py` line ~348 to:
- `llama-3.1-8b-instant` (fastest, recommended)
- `llama-3.1-70b-versatile` (more capable)
- `mixtral-8x7b-32768` (alternative)
- `gemma-7b-it` (alternative)

## Troubleshooting

**Error: "No module named 'groq'"**
- Run: `pip install groq`

**Error: "Invalid API key"**
- Check that your GROQ_API_KEY environment variable is set correctly
- Verify the API key in Groq console

**Still using pattern matching?**
- Check that `GROQ_API_KEY` is set: `echo $GROQ_API_KEY`
- Restart the Flask app after setting the variable

## Free Tier Limits

Groq Developer Plan includes:
- Free API access
- High rate limits
- Fast inference speeds

Check https://console.groq.com/ for current limits and usage.
