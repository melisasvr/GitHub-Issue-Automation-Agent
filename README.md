# 🤖 GitHub Issue Automation Agent

An AI-powered agent that automatically fetches, analyzes, classifies, and responds to GitHub issues using **LangGraph**, **Groq (LLaMA 3.3 70B)**, and **PyGitHub**.

---

## ✨ Features

- **📋 AI Summarization** — Generates structured summaries with problem, context, and expected behavior
- **🏷️ Auto Classification** — Classifies issues as `bug`, `feature_request`, `enhancement`, `question`, `documentation`, or `invalid.`
- **🔖 Label Suggestions** — Recommends relevant GitHub labels with priority levels
- **🔍 Similar Issue Detector** — Searches the repo for related open/closed issues
- **💡 Recommendations** — Provides actionable next steps or fix outlines
- **✉️ Draft Maintainer Reply** — Generates a professional, ready-to-post GitHub comment
- **📦 Multi-Issue Batch Processing** — Analyze multiple issues in one command
- **💾 Save Reports to File** — Exports full `.txt` reports per issue
- **🚀 Post to GitHub** — Optionally posts the draft response as a real comment (on repos you own)

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| [LangGraph](https://github.com/langchain-ai/langgraph) | Agent pipeline / graph orchestration |
| [Groq](https://console.groq.com) | LLM inference (LLaMA 3.3 70B — free tier) |
| [PyGitHub](https://github.com/PyGithub/PyGithub) | GitHub API access |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | Environment variable management |

---

## ⚙️ Setup

### 1. Clone the repo

```bash
git clone https://github.com/your-username/github-issue-agent.git
cd github-issue-agent
```

### 2. Install dependencies

```bash
pip install langgraph langchain-groq PyGithub python-dotenv
```

### 3. Get your API keys

**Groq API Key (Free)**
- Go to [console.groq.com](https://console.groq.com)
- Create a free account (no credit card needed)
- Generate an API key

**GitHub Personal Access Token**
- Go to GitHub → Settings → Developer Settings
- Personal Access Tokens → Tokens (Classic)
- Click **Generate new token**
- Check the `repo` scope (or `public_repo` for public repos only)
- Copy the token immediately

### 4. Create a `.env` file

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxx
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
```

---

## 🚀 Usage

### Interactive Mode (no flags needed)
```bash
python agent.py
```
The agent will ask you for the repo, issue numbers, and options step by step.

### Single Issue
```bash
python agent.py --repo microsoft/vscode --issues 100 --save
```

### Multiple Issues
```bash
python agent.py --repo microsoft/vscode --issues 100,101,102 --save
```

### Post Response to GitHub (your own repo only)
```bash
python agent.py --repo your-username/your-repo --issues 1 --post --save
```

### All CLI Flags

| Flag | Description |
|------|-------------|
| `--repo` | GitHub repo in `owner/repo` format |
| `--issues` | Issue number(s). Single: `100` or Multiple: `100,101,102` |
| `--save` | Save the output report to a `.txt` file |
| `--post` | Post the draft response as a GitHub comment (requires write access) |

---

## 🔄 Agent Pipeline

```
fetch_issue → summarize → classify → recommend → draft_response → suggest_labels → find_similar_issues → post_to_github → END
```

Each issue passes through 8 LangGraph nodes in sequence:

1. **fetch_issue** — Fetches title, body, labels, comments, and author from GitHub
2. **summarize** — Generates a structured summary (problem / context / expected behavior)
3. **classify** — Classifies the issue into one of 6 categories
4. **recommend** — Produces actionable next steps or a fix outline
5. **draft_response** — Writes a professional maintainer reply
6. **suggest_labels** — Recommends GitHub labels with priority levels
7. **find_similar_issues** — Searches the repo for related issues
8. **post_to_github** — Optionally posts the response as a comment

---

## 📄 Sample Output

```
============================================================
📋 SUMMARY
============================================================
- Problem: Broken GitHub link resulting in a 404 error.
- Context: Link located on https://code.visualstudio.com/Home/Connect
- Expected Behavior: Link should direct to a valid repository.

🏷️  CLASSIFICATION: BUG

🔖 SUGGESTED LABELS
bug, priority: medium, needs investigation

🔍 SIMILAR ISSUES
  #296867 [OPEN] Chat: [Sub-]agent intervention
  #296866 [OPEN] Presence of Kitschy Emojis in Professional Product

💡 RECOMMENDATIONS
* Verify the GitHub repository URL
* Update the broken link on the website
* Add automated link validation to prevent future issues

✉️  DRAFT MAINTAINER RESPONSE
Thanks for reporting this issue. We acknowledge the broken link
and will verify, update, and test the correct repository URL.

💾 Report saved to: issue_report_microsoft_vscode_100_20260222.txt
✅ All issues processed!
```

---

## ⚠️ Notes

- The **Post to GitHub** feature only works on repositories where your token has **write access**. You cannot post comments on repos you don't own (e.g. `microsoft/vscode`).
- Groq's free tier has rate limits. If processing many issues, you may need to add small delays between requests.
- Reports are saved in the same directory as `agent.py`.

---

## 📁 Project Structure

```
github-issue-agent/
├── agent.py          # Main agent code
├── .env              # API keys (never commit this!)
├── .gitignore        # Should include .env
├── index.html        # Project website
├── README.md         # This file
└── issue_report_*.txt  # Generated reports (auto-created)
```

---

## 🔒 .gitignore

Make sure your `.env` file is never committed:

```gitignore
.env
*.txt
__pycache__/
*.pyc
```

---

## 🤝 Contributing

Contributions are very welcome! If you'd like to collaborate on this project, feel free to:

- **Fork** the repository and submit a **Pull Request**
- **Open an issue** if you find a bug or have a feature idea
- **Suggest improvements** to the agent pipeline, UI, or documentation
- **Share** the project with others who might find it useful

Whether it's a small fix, a new feature, or a completely new idea, all contributions are appreciated. Let's build something great together! 🚀

To get started:
```bash
# 1. Fork the repo on GitHub
# 2. Clone your fork
git clone https://github.com/your-username/github-issue-agent.git

# 3. Create a new branch
git checkout -b feature/your-feature-name

# 4. Make your changes and commit
git commit -m "Add: your feature description."

# 5. Push and open a Pull Request
git push origin feature/your-feature-name
```

---

## 📜 License
```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including, without limitation, the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES, OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT, OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
