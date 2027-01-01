# DebugMate

**Squash bugs. Earn XP. Level up your debugging.**

DebugMate is a gamified error tracker. Paste a stack trace or upload a log, and AI explains the likely root cause and how to fix it. Every bug you defeat earns XP, badges and a place in your trophy room.

**[Play the live demo](https://debugmate.streamlit.app)**

> The first request can be slow if the server has been idle.

## Screenshot

![DebugMate bug lair](docs/bug-page.png)

## Demo

https://github.com/user-attachments/assets/4800ab34-c6f0-4565-ae8f-5707967c9169


## Key features

- **AI bug analysis:** root cause, explanation, fixes and prevention tips, validated before saving
- **Duplicate detection:** a repeated error reuses the earlier analysis instead of spending tokens
- **Private accounts:** JWT login, bcrypt password hashing and per-user data isolation
- **Log upload:** drop in a `.log` or `.txt` file up to 20 KB
- **Search and stats:** search past bugs and track token usage
- **Game UI:** XP, levels, badges, bug battles and a trophy room
- **Rate limiting:** a per-user cap on AI requests

## Quick start (Windows PowerShell)

You need Python 3.10+, Git and a free [Groq API key](https://console.groq.com/keys).

```powershell
git clone https://github.com/sancharisaha-dev/DebugMate.git
cd DebugMate
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and set:

- `GROQ_API_KEY`: your Groq key
- `JWT_ACCESS_SECRET`: any random string of 32 or more characters

No database setup is needed, as SQLite is used by default. Start the API:

```powershell
uvicorn app:app --reload
```

In a second terminal, in the same folder, start the game:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run frontend.py
```

Open http://localhost:8501. API docs are at http://127.0.0.1:8000/docs.

## Usage

1. Create a player account.
2. Open **Catch a bug** and paste this:

```
Traceback (most recent call last):
  File "cart.py", line 5, in first_item
    return items[0]
IndexError: list index out of range
```

3. Click **Throw the net**, wait a few seconds, then click **Refresh** to see its weak spot.
4. Fix the bug in your code, then click **Defeat bug** to claim your XP.

## Tech stack

- **Frontend:** Streamlit, with GSAP and Lenis for motion
- **Backend:** FastAPI, Pydantic
- **Database:** PostgreSQL (Neon) or SQLite, with SQLAlchemy
- **AI:** Groq
- **Auth:** PyJWT, bcrypt
- **Testing:** pytest
- **Hosting:** Render (API), Streamlit Community Cloud (frontend)

## How it works

```
Streamlit  -->  FastAPI  -->  PostgreSQL / SQLite
                   |
                   +------->  Groq
```

## Tests

```powershell
pytest
```

Covers login protection, report isolation and duplicate detection, without calling Groq.

## Author

Sanchari Saha ([@sancharisaha-dev](https://github.com/sancharisaha-dev))
