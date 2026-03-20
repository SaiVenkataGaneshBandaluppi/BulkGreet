<div align="center">
  <img src="assets/logo.svg" alt="BulkGreet Logo" width="80" />
  <h1>BulkGreet</h1>
  <p>Send personalised WhatsApp messages in bulk — free, no API keys required.</p>
</div>

---

[Demo GIF here]

---

## What it does

BulkGreet lets you upload a CSV file of contacts and a message template, then automatically sends a personalised WhatsApp message to each contact via WhatsApp Web. The browser window is visible during sending — no API, no business account, no subscription required.

---

## Features

- Upload contacts from a CSV file with name and phone columns
- Validate phone numbers and preview invalid rows before sending
- Write a message template with `{name}` placeholder for personalisation
- Live message preview before sending
- Adjustable delay between messages (5 to 30 seconds)
- Estimated total send time displayed before you start
- WhatsApp Web session saved after first QR scan — no rescanning needed
- Real-time progress log in the browser as messages are sent
- Automatic results export to CSV with status per contact
- Download results directly from the UI

---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Automation:** Playwright with Chromium
- **Frontend:** HTML, CSS, JavaScript (no frameworks, no CDN)
- **Real-time updates:** Server-Sent Events (SSE)
- **CSV parsing:** Python standard library

---

## Prerequisites

- Python 3.11 or higher
- pip
- Playwright Chromium (installed separately after pip install)

---

## Setup

**1. Clone the repository**

```bash
git clone git@github.com:SaiVenkataGaneshBandaluppi/BulkGreet.git
cd BulkGreet
```

**2. Create your environment file**

```bash
cp .env.example .env
```

Edit `.env` if you want to change the host, port, or default delay.

**3. Install Python dependencies**

```bash
pip install -r requirements.txt
```

**4. Install Playwright Chromium**

```bash
playwright install chromium
```

**5. Start the server**

```bash
uvicorn app.main:app --reload
```

Open your browser and go to: `http://127.0.0.1:8000`

---

## Usage

### Step 1 — Upload contacts

Prepare a CSV file with the following columns:

```
name,phone
Alice Johnson,+14155552671
Bob Smith,+447911123456
Carlos Rivera,+521234567890
```

Click the upload area or drag and drop your CSV file. Invalid rows are highlighted with the reason — they are automatically skipped.

### Step 2 — Write your message

Enter your message in the template box. Use `{name}` where you want the contact's name to appear.

Example:

```
Hello {name}, I wanted to personally reach out to you today. Let me know if you have any questions.
```

The live preview on the right shows exactly how the message will look for the first contact.

### Step 3 — Set the delay and send

Use the slider to choose a delay between 5 and 30 seconds. The estimated total time is shown below the slider.

Click **Start Sending**. A Chromium browser window will open automatically.

- **First run:** Scan the QR code shown in the browser window using your WhatsApp mobile app. Your session will be saved.
- **Subsequent runs:** The session is restored automatically — no QR scan needed.

### Step 4 — Monitor progress

The progress log in the UI shows each contact's name, phone number, and whether the message was sent or failed. A progress bar tracks overall completion.

### Step 5 — Download results

When complete, a summary shows total sent, failed, and skipped counts. Click **Download Results CSV** to get a file with columns:

```
name, phone, status, timestamp
```

Results are also saved automatically to the `exports/` folder.

---

## CSV Format

Your CSV file must have at minimum these two columns (column names are case-insensitive):

| Column | Description                                      |
|--------|--------------------------------------------------|
| name   | Display name of the contact                      |
| phone  | Phone number with country code, e.g. +14155552671 |

Additional columns in the CSV are ignored.

Example file:

```csv
name,phone
Alice Johnson,+14155552671
Bob Smith,+447911123456
Invalid Row,12345
```

The third row above would be flagged as invalid (missing country code) and skipped.

---

## Important Notes

- **The send delay is mandatory.** Sending messages too quickly is one of the primary reasons WhatsApp accounts get temporarily or permanently banned. Do not attempt to bypass or reduce this delay below 5 seconds.
- **WhatsApp session persistence:** The `whatsapp-session/` folder stores your browser session. Do not delete this folder unless you want to re-scan the QR code. It is listed in `.gitignore` and will never be committed.
- **Phone number format:** All phone numbers must include the country code with a `+` prefix (e.g. `+1` for USA, `+44` for UK). Numbers without a country code are rejected.
- **This tool uses WhatsApp Web.** It is intended for personal use. Review WhatsApp's Terms of Service before using this tool at scale.

---

## License

MIT — see [LICENSE](LICENSE)
