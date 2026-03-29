# SahaSplit - Voice Expense Tracker

A lightweight web application for tracking shared expenses with voice input, graph-based debt tracking, and automatic expense simplification.

## Features

- 🎤 **Voice-to-Text**: Record expenses using your voice (open-source Whisper runs locally)
- 🤖 **LLM Integration**: Automatically extracts expense information from natural language
- 📊 **Graph-Based Tracking**: Visualizes debts as a graph with edges representing expenses
- 🔄 **Expense Simplification**: Uses shortest path algorithm to minimize transactions
- 💰 **Real-time Balances**: See who owes what to whom at any time
- 🔗 **Connection Checking**: Verify if two people are connected in the debt graph

## Requirements

- Python 3.8+
- Flask
- [Open-source Whisper](https://github.com/openai/whisper) (installed via `openai-whisper`; needs PyTorch and **ffmpeg** on the system for audio decoding)
- Modern browser with microphone support (Chrome, Edge)

## Installation

1. Clone or download this repository

2. Install **ffmpeg** (required for Whisper to decode webm/mp3 etc.):
   - **macOS**: `brew install ffmpeg`
   - **Ubuntu/Debian**: `sudo apt install ffmpeg`
   - **Windows**: download from https://ffmpeg.org/

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. (Optional) Set up Groq API for better expense extraction:
```bash
export GROQ_API_KEY="your-api-key-here"
```
   - The app works without this, using pattern matching as fallback
   - Get a free API key at https://console.groq.com/
   - See GROQ_SETUP.md for detailed instructions

## Running Locally

```bash
python app.py
```

Then open http://localhost:800 in your browser.

## Deployment to AWS (1GB RAM)

### Option 1: AWS Elastic Beanstalk

1. Install EB CLI:
```bash
pip install awsebcli
```

2. Initialize EB:
```bash
eb init -p python-3.11 sahasplit-app
eb create sahasplit-env
```

3. Deploy:
```bash
eb deploy
```

### Option 2: AWS EC2

1. Launch an EC2 instance (t2.micro or t3.micro - 1GB RAM)
2. SSH into the instance
3. Install Python 3 and pip
4. Clone the repository
5. Install dependencies: `pip install -r requirements.txt`
6. Run with gunicorn: `gunicorn app:app --bind 0.0.0.0:80`

### Option 3: AWS Lightsail

1. Create a Lightsail instance (512MB or 1GB RAM)
2. Follow EC2 deployment steps

## Usage

1. **Add Members**: Enter member names and press Enter
2. **Record Expense**: Click the microphone button and speak your expense
   - Example: "Abhijith owes Naina 50 dollars and Naina owes Shyam 57 dollars"
3. **Manual Entry**: Or enter expenses manually
4. **View Balances**: See all debts and credits in real-time
5. **Simplified View**: See the minimized transaction list

## How It Works

### Graph Structure
- Each person is a node
- Each expense creates a directed edge (from → to) with an amount
- If two people aren't connected, the amount is 0

### Expense Simplification
The app uses a greedy algorithm to minimize the number of transactions:
- Calculates net balance for each person
- Matches debtors with creditors
- Creates minimal set of transactions to settle all debts

### Voice Processing Pipeline
1. Voice → Audio (recorded in browser, sent as file)
2. Audio → Text (open-source Whisper on server)
3. Text → LLM or pattern matching extracts: who owes whom and how much
4. Updates graph with new edges
5. Recalculates balances and simplified expenses

## Example

Input: "Abhijith owes Naina 50 dollars and Naina owes Shyam 57 dollars"

Creates:
- Node: abhijith
- Node: naina  
- Node: shyam
- Edge: abhijith → naina ($50)
- Edge: naina → shyam ($57)

Simplified output:
- abhijith owes naina: $50
- naina owes shyam: $57

## API Endpoints

- `POST /api/members` - Add members
- `GET /api/members` - Get all members
- `POST /api/expense` - Add manual expense
- `POST /api/voice-text` - Process voice transcript
- `GET /api/balances` - Get all balances
- `GET /api/connection?person1=X&person2=Y` - Check connection
- `POST /api/reset` - Reset graph

## Notes

- The app is designed to be lightweight for 1GB RAM servers
- Uses in-memory storage (resets on server restart)
- For production, consider adding a database
- For voice, ensure ffmpeg is installed so Whisper can decode browser-recorded audio (e.g. webm). On low-memory servers set `WHISPER_MODEL=tiny` (default is `base`).

## License

MIT
