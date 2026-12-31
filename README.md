# NMREC Floating Chat Widget (simple database + optional free-tier API)

A small floating chat launcher, compact conversation panel, Flask API, SQLite knowledge base and polite official-website indexer. It intentionally does **not** use a vector database, embeddings, LangChain, or a separate RAG framework. Search is SQLite FTS5 keyword search; an optional Gemini API key rewrites the retrieved official text into a short answer.

## What is included

- `app.py` — backend API, CORS allow-list, small request throttle, Gemini call and database-only fallback.
- `db.py` — SQLite schema, searchable chunks and full-text retrieval.
- `sync_knowledge.py` — crawl public HTML pages and extract text from PDFs on the official NMREC domain, then rebuild `knowledge.db`.
- `static/widget.js` — self-contained, bottom-right floating widget designed to avoid modifying the host website's styles. Assistant answers highlight the direct answer and render paragraphs, headings, and lists with readable spacing.
- `templates/demo.html` — local preview page.
- `data/seed_pages.json` — small official-site excerpts so basic contact/overview questions work before the first crawl.

## 1. Run on Windows (beginner steps)

Install Python 3.11 or 3.12 from https://www.python.org/downloads/ and make sure **Add Python to PATH** is checked.

Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` in Notepad. A Gemini API key is optional. If you have an eligible free-tier key, paste it after `GEMINI_API_KEY=`. Keep it private. Do not put the key in `widget.js` or in the college HTML. Check the current model name and your project's quota in Google AI Studio before using it.

Index the live college website (requires internet access):

```powershell
python sync_knowledge.py --max-pages 250 --delay 0.25
```

This reads same-domain public pages, checks `robots.txt` where accessible, uses a delay between requests, and includes extractable text from PDFs. It can take time on a slow connection. Review the indexed content and check the console output for skipped pages. If the college site blocks automated access or the connection fails, the built-in seed excerpts remain available; retry later or add pages through `data/seed_pages.json`.

Start the app:

```powershell
python app.py
```

Open http://127.0.0.1:5000. Click the blue chat icon in the **bottom-right corner**. Try “What is the counselling code for B.Tech?”, “What is the college address?” and “Which departments are listed?”.

Health check: http://127.0.0.1:5000/api/health

## 2. Free model API key (optional)

1. Open https://aistudio.google.com/ and create a Gemini API key if your account/project is eligible for free-tier API access.
2. Set `GEMINI_API_KEY` in `.env`.
3. Confirm `GEMINI_MODEL` is currently supported by your project and that its rate limit is non-zero.
4. Restart `python app.py`.

The API key stays on the backend. If no key is set, if the API quota is exceeded, or if the provider is unavailable, the chatbot falls back to concise extractive answers from SQLite. Answers are formatted with a direct first line, punctuation, and separate bullets when supporting facts are needed. The free tier is limited and eligibility/model quotas can change; do not treat it as an unlimited production API.

**Privacy note:** the current Gemini free-tier terms say submitted content may be used to improve Google's products. Avoid collecting student IDs, passwords, personal records, or other sensitive information in this public chatbot. If the college requires stricter data handling, use a provider/tier with appropriate terms or the database-only mode.

## 3. Embed the widget in the official college website

First deploy this Flask application and copy its HTTPS base URL, e.g. `https://YOUR-SERVICE.onrender.com` (use the actual URL you receive). In the backend environment variables, set:

```text
ALLOWED_ORIGINS=https://www.nmrec.edu.in,https://nmrec.edu.in
```

Then add the following one-line script tag to the global footer/template of the NMREC site, just before `</body>`:

```html
<script src="https://YOUR-SERVICE.onrender.com/widget.js" data-api-base="https://YOUR-SERVICE.onrender.com" data-position="right" data-brand="NMREC Bot" defer></script>
```

Replace `YOUR-SERVICE.onrender.com` with the real deployed hostname. Use the script tag only once. It inserts its own isolated elements and CSS; it does not require an iframe or alter your website's layout. The widget is on the bottom-right by default. Set `data-position="left"` only if you deliberately want it on the left.

If you cannot edit the college theme directly, give the tag to the website administrator. Do **not** paste the Gemini key into the official website's source.

## 4. Deploy to Render (free prototype)

1. Crawl and build `knowledge.db` locally first. The database file should be present before you push the project.
2. Put this project in a Git repository and push it to GitHub. Include `knowledge.db` so the indexed knowledge is part of the deployment.
3. In Render, create a Web Service from the repository. `render.yaml` provides the starter settings; choose the Free instance if available.
4. Set `GEMINI_API_KEY` as a Render environment variable (optional) and set `ALLOWED_ORIGINS` to both official domain variants.
5. Deploy and open `https://YOUR-SERVICE.onrender.com/api/health`.
6. Test the chat on the service's `/` preview page before embedding it into the college website.

**Render free-tier caveat:** free web services can sleep after inactivity, may take around a minute to wake, and their local filesystem is ephemeral. The checked-in `knowledge.db` is restored from each deployment, but crawl changes made only on the running service may be lost. Re-run the crawler locally and redeploy to refresh the knowledge. Free hosting is suitable for a prototype/demo, not a guaranteed production service for an official college website; confirm the college's uptime, privacy, and support requirements before launch.

## 5. Refreshing knowledge

When official website content changes, run `python sync_knowledge.py` locally and redeploy the updated `knowledge.db`. For a specific missing page, make sure its URL is linked or included in the official sitemap, or add a short sourced excerpt to `data/seed_pages.json`. The bot must not guess if the indexed official content doesn't answer the question.

## 6. Important limitations

- “Entire website” means only pages the public crawler can fetch and text that can be extracted. Login-only content, blocked pages, scans without a text layer, and inaccessible files will not be indexed automatically.
- Keyword search is deliberately simple. It is cheaper and easier to maintain than embeddings/vector RAG, but some paraphrased questions may retrieve weaker matches. Expand the knowledge base and test typical student questions before launch.
- The included rate limiter is in-memory and resets when the service restarts. A public production deployment should add stronger abuse controls, monitoring, and a maintained data-refresh process.
