# EchoChamber.AI

## Project Overview
EchoChamber.AI is a tool designed to analyze YouTube comment sections to detect "echo chamber" dynamics. It utilizes the Gemini API to analyze individual comments for sentiment, stance, emotion, and toxicity, and then aggregates these metrics to calculate an overall "Echo Score".

## Project Report & Analysis
For a detailed analysis of the project's methodology, including a validation of the Echo Score formula and hypothetical case studies (Dhruv Rathee vs. Shyam Sharma), please refer to the [Project Report](PROJECT_REPORT.md).

## Quick Start

### Backend
1. Navigate to `backend/`
2. Install dependencies: `pip install -r requirements.txt`
3. Set up `.env` with `YOUTUBE_API_KEY` and `GEMINI_API_KEY`
4. Run server: `uvicorn server:app --reload --port 8000`

### Frontend
1. Navigate to `frontend/`
2. Install dependencies: `npm install`
3. Run app: `npm start`
