# SahaSplit – Voice Expense Tracker

A voice-powered Chrome extension that sits on top of Splitwise. Speak your expense naturally, and SahaSplit parses it with an LLM and adds it directly to Splitwise.

## How it works

1. A floating mic button is injected into `secure.splitwise.com`
2. You speak — e.g. *"I paid $60 for dinner with John and Sarah"*
3. The browser captures your voice via the Web Speech API
4. The transcript is sent to a local Flask server
5. An LLM (Groq / llama-3.1-8b-instant) extracts amount, description, payer, and who owes what
6. The expense is created in Splitwise via their API

---

## Setup

### Prerequisites

- Python 3.8+
- Chrome browser
- A [Splitwise account](https://splitwise.com)
- A free [Groq API key](https://console.groq.com) (for LLM parsing; regex fallback works without it)

---

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

---

### 2. Register a Splitwise OAuth app

1. Go to [secure.splitwise.com/apps/register](https://secure.splitwise.com/apps/register)
2. Fill in:
   - **App name**: SahaSplit
   - **Homepage URL**: `http://localhost:8000`
   - **Callback URL**: `http://localhost:8000/oauth/callback`
3. Copy the **Client ID** and **Client Secret**

---

### 3. Configure environment

Copy `.env` and fill in your credentials:

```bash
SPLITWISE_CLIENT_ID=your_client_id
SPLITWISE_CLIENT_SECRET=your_client_secret
GROQ_API_KEY=your_groq_api_key   # optional but recommended
BASE_URL=http://localhost:8000
SECRET_KEY=change-me-to-a-random-string
PORT=8000
```

---

### 4. Start the Flask server

```bash
python app.py
```

Open [http://localhost:8000](http://localhost:8000) and click **Connect to Splitwise** to complete the OAuth flow.

---

### 5. Load the Chrome extension

1. Open Chrome and go to `chrome://extensions`
2. Enable **Developer mode** (toggle in the top-right)
3. Click **Load unpacked**
4. Select the `extension/` folder inside this project

---

### 6. Use it on Splitwise

1. Go to [secure.splitwise.com](https://secure.splitwise.com)
2. A green mic button appears in the bottom-right corner
3. Click it and speak your expense:
   - *"I paid $60 for dinner with John and Sarah"*
   - *"John owes me $30 for groceries"*
   - *"Split $120 for rent with Maya and Alex"*
4. Review the transcript, then click **Add Expense**

> If you ever change the server URL (e.g. for a deployed version), click the SahaSplit icon in Chrome's toolbar to update it.

---

## Project structure

```
sahasplit/
├── app.py                  # Flask server — OAuth flow + /api/add-expense endpoint
├── splitwise_client.py     # Splitwise API v3 wrapper
├── nlp.py                  # LLM (Groq) + regex expense parser
├── requirements.txt
├── .env                    # Credentials (never commit this)
├── templates/              # OAuth setup web UI
└── extension/              # Chrome extension
    ├── manifest.json
    ├── content.js          # Injects mic button into Splitwise
    ├── content.css         # Floating UI styles
    ├── popup.html          # Extension settings popup
    ├── popup.js
    └── icon.png
```

---

## API

The Flask server exposes one main endpoint used by the extension:

| Method | Path | Body | Returns |
|--------|------|------|---------|
| `POST` | `/api/add-expense` | `{"text": "I paid $60 for dinner with John"}` | `{"success": true, "message": "Added $60..."}` |

---

## Expense parsing examples

| Speech | Parsed as |
|--------|-----------|
| "I paid $60 for dinner with John and Sarah" | You paid $60; John and Sarah each owe $20 |
| "John owes me $50 for groceries" | John owes you $50 |
| "Split $90 for uber with Maya" | You and Maya each owe $45 |

Falls back to regex parsing if Groq is unavailable (amount + keyword detection only).

---

## Deployment

To use the extension from anywhere (not just localhost):

1. Deploy the Flask app (e.g. Fly.io, Render, AWS)
2. Update `BASE_URL` in `.env` to your public URL
3. Update the **Callback URL** in your Splitwise app settings
4. In Chrome, click the SahaSplit toolbar icon and update the server URL

---

## License

MIT
