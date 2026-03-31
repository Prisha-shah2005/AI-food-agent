# 🤖 AI Food Ordering Agent

This project combines:

- 🤖 Sentinel (AI Agent using Telegram + Groq)
- 🍔 MunchMate (Food Ordering Backend)

## Features
- Natural language ordering
- AI-powered parsing
- Telegram integration
- FastAPI backend

## How it works
User → Telegram → Sentinel → MunchMate → Order

## Run Locally

### MunchMate
uvicorn main:app --reload --port 8000

### Sentinel
python main.py
