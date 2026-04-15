# KBC Quiz Game (CLI + Flask Frontend)

An advanced KBC-inspired quiz game with:
- CLI version in Python
- Flask serving frontend pages/static files
- Render-ready deployment setup

## Features

- 4-option MCQ quiz with prize ladder
- Timer per question
- Lifelines: 50-50 and Skip
- Difficulty levels: easy, medium, hard
- Question data from JSON
- Correct/wrong feedback and game-over flow
- High score persistence

Flask web mode in this project is frontend-only:
- Flask serves the web page and static files
- Questions are loaded from `questions.json`
- High score is stored in browser localStorage
- No quiz API backend logic is required

## Project Structure

- `main.py` - CLI game
- `app.py` - Flask app (frontend serving)
- `questions.json` - shared question bank
- `highscore.json` - high score file (auto-created)
- `templates/index.html` - Flask template
- `static/styles.css` - frontend styles
- `static/app.js` - frontend logic
- `requirements.txt` - Python dependencies
- `Procfile` - Render process definition
- `render.yaml` - Render blueprint config

## Run Locally (Flask Web)

1. Create/activate your virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run Flask app:

```bash
python app.py
```

4. Open in browser:

```text
http://localhost:5000
```

This mode serves the frontend from Flask and reads questions from `/questions.json`.

## Run Locally (CLI)

```bash
python main.py
```

## Deploy On Render

1. Push this project to GitHub.
2. In Render, choose "New +" -> "Blueprint" (for `render.yaml`) or "Web Service".
3. Select your repository.
4. If using Web Service setup manually:
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app`
5. Deploy.

After deploy, your project URL will look like:

```text
https://kbc-quiz-game.onrender.com
```

You can share that URL with anyone.

## JSON Question Format

```json
{
  "question": "Question text",
  "options": ["Option A", "Option B", "Option C", "Option D"],
  "correct_answer": "A",
  "difficulty": "easy"
}
```

Rules:
- `options` must contain exactly 4 values
- `correct_answer` must be one of `A`, `B`, `C`, `D`
- `difficulty` must be one of `easy`, `medium`, `hard`
