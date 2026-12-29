# Savvy Yute website

Live: https://www.savvyyute.com
Test site: https://staging--savvyyute.netlify.app (branch `staging`, Netlify login required)

- `content/site.json` holds all the text.
- `tools/template.html` holds the design, form and shared parts of every page.
- `python3 tools/build.py` combines them into `index.html`, `work.html` and `hip-hop-cabin.html`. Run it after every edit, and don't edit those three pages by hand.
- `netlify/functions/inquiry.mjs` emails the contact form through Resend.

Changes go to `staging` first. Merging `staging` into `main` publishes them.
