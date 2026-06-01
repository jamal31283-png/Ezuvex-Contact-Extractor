Ezuvex Contact Extractor - Vercel Ready v14

Structure:
- index.html: normal Ezuvex Contact Extractor page
- haking-mode.html: Haking Mode webpage shell
- assets/haking-mode.css: full hacker style CSS
- assets/haking-mode.js: full JavaScript UI and result rendering
- api/haking_extract.py: Python Vercel serverless extraction API

This means Haking Mode is NOT only HTML. It uses:
- Python backend API for extraction
- JavaScript frontend engine for operation/result handling
- CSS hacker/matrix design for the interface
- Minimal HTML shell only for the browser page

Deploy:
1. Upload this folder to GitHub.
2. Import the repo in Vercel.
3. Framework preset: Other.
4. Build command: blank.
5. Output directory: blank/default.
6. Deploy.

Important:
The extractor is for public website contact discovery. Server-side Python reduces browser CORS limitations, but no honest tool can guarantee every website will allow automated requests.
