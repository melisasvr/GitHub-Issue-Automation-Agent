import os
import sys
import argparse
from datetime import datetime
from dotenv import load_dotenv
from github import Github, Auth
from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq

load_dotenv()

# ── LLM ──────────────────────────────────────────────────────────────────────
llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0
)

# ── GitHub Client ─────────────────────────────────────────────────────────────
def get_github_client():
    auth = Auth.Token(os.getenv("GITHUB_TOKEN"))
    return Github(auth=auth)

# ── State ─────────────────────────────────────────────────────────────────────
class IssueState(TypedDict):
    repo_name: str
    issue_number: int
    raw_issue: Optional[dict]
    summary: Optional[str]
    classification: Optional[str]
    recommendations: Optional[str]
    draft_response: Optional[str]
    suggested_labels: Optional[List[str]]
    similar_issues: Optional[List[dict]]
    post_to_github: bool

# ── Nodes ─────────────────────────────────────────────────────────────────────
def fetch_issue_node(state: IssueState) -> IssueState:
    """Fetch issue data from GitHub."""
    g = get_github_client()
    repo = g.get_repo(state["repo_name"])
    issue = repo.get_issue(state["issue_number"])

    state["raw_issue"] = {
        "title": issue.title,
        "body": issue.body or "",
        "labels": [l.name for l in issue.labels],
        "state": issue.state,
        "comments": [c.body for c in issue.get_comments()],
        "author": issue.user.login,
        "created_at": str(issue.created_at),
    }
    return state


def summarize_node(state: IssueState) -> IssueState:
    """Summarize the issue."""
    issue = state["raw_issue"]
    prompt = f"""
You are a GitHub maintainer assistant. Summarize this issue clearly.
Structure your summary as:
- **Problem:** What is broken or missing?
- **Context:** Relevant background or environment details.
- **Expected Behavior:** What should happen instead?

Issue Title: {issue['title']}
Author: {issue['author']}
Labels: {issue['labels']}
Body:
{issue['body']}

Comments:
{chr(10).join(issue['comments']) or 'None'}
"""
    response = llm.invoke(prompt)
    state["summary"] = response.content
    return state


def classify_node(state: IssueState) -> IssueState:
    """Classify the issue type."""
    prompt = f"""
Classify this GitHub issue into ONE of these categories:
- bug
- feature_request
- question
- enhancement
- documentation
- invalid

Reply with ONLY the category word, nothing else.

Issue Title: {state['raw_issue']['title']}
Body: {state['raw_issue']['body']}
"""
    response = llm.invoke(prompt)
    state["classification"] = response.content.strip().lower()
    return state


def recommend_node(state: IssueState) -> IssueState:
    """Recommend next steps or a fix outline."""
    prompt = f"""
You are a senior developer reviewing a GitHub issue.
Based on the summary and classification below, recommend clear next steps or a fix outline.

Classification: {state['classification']}
Summary:
{state['summary']}

Keep it concise, actionable, and developer-friendly. Use bullet points.
"""
    response = llm.invoke(prompt)
    state["recommendations"] = response.content
    return state


def draft_response_node(state: IssueState) -> IssueState:
    """Draft a professional maintainer response."""
    prompt = f"""
You are a professional open-source maintainer. Write a concise, friendly GitHub issue response.

Use this information:
- Classification: {state['classification']}
- Summary: {state['summary']}
- Recommendations: {state['recommendations']}

Guidelines:
- Thank the author briefly
- Acknowledge the issue
- Share next steps or ask for clarification if needed
- Keep it under 150 words
- Use markdown formatting
"""
    response = llm.invoke(prompt)
    state["draft_response"] = response.content
    return state


def suggest_labels_node(state: IssueState) -> IssueState:
    """Suggest GitHub labels based on classification and content."""
    prompt = f"""
You are a GitHub maintainer. Suggest relevant labels for this issue.
Choose from common GitHub labels like: bug, enhancement, documentation, question,
help wanted, good first issue, invalid, wontfix, duplicate, priority: high,
priority: medium, priority: low, needs investigation, needs reproduction.

You can also suggest custom labels that make sense.

Classification: {state['classification']}
Issue Title: {state['raw_issue']['title']}
Summary: {state['summary']}

Reply with ONLY a comma-separated list of label names, nothing else.
Example: bug, priority: high, needs reproduction
"""
    response = llm.invoke(prompt)
    labels = [l.strip() for l in response.content.strip().split(",")]
    state["suggested_labels"] = labels
    return state


def find_similar_issues_node(state: IssueState) -> IssueState:
    """Search for similar issues in the same repo."""
    g = get_github_client()
    repo = g.get_repo(state["repo_name"])

    # Extract keywords from the title for search
    title_words = state["raw_issue"]["title"].split()
    keywords = " ".join(title_words[:5])  # Use first 5 words as search query

    similar = []
    try:
        # Search open and closed issues
        issues = repo.get_issues(state="all")
        current_number = state["issue_number"]

        for issue in issues:
            if issue.number == current_number:
                continue
            # Simple keyword match on title
            if any(word.lower() in issue.title.lower() for word in title_words[:3]):
                similar.append({
                    "number": issue.number,
                    "title": issue.title,
                    "state": issue.state,
                    "url": issue.html_url,
                    "created_at": str(issue.created_at),
                })
            if len(similar) >= 5:  # Limit to 5 similar issues
                break
    except Exception as e:
        similar = [{"error": str(e)}]

    state["similar_issues"] = similar
    return state


def post_to_github_node(state: IssueState) -> IssueState:
    """Post the draft response as a comment on the GitHub issue."""
    if not state.get("post_to_github", False):
        return state

    g = get_github_client()
    repo = g.get_repo(state["repo_name"])
    issue = repo.get_issue(state["issue_number"])
    issue.create_comment(state["draft_response"])
    print("\n✅ Response successfully posted to GitHub!")
    return state


# ── Save Output to File ───────────────────────────────────────────────────────
def save_output_to_file(result: dict, repo_name: str, issue_number: int):
    """Save the analysis result to a .txt file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_repo = repo_name.replace("/", "_")
    filename = f"issue_report_{safe_repo}_{issue_number}_{timestamp}.txt"

    with open(filename, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write(f"GITHUB ISSUE AUTOMATION AGENT REPORT\n")
        f.write(f"Repo: {repo_name} | Issue: #{issue_number}\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")

        f.write("📋 SUMMARY\n")
        f.write("-" * 60 + "\n")
        f.write(result["summary"] + "\n\n")

        f.write(f"🏷️  CLASSIFICATION: {result['classification'].upper()}\n\n")

        f.write("🔖 SUGGESTED LABELS\n")
        f.write("-" * 60 + "\n")
        f.write(", ".join(result["suggested_labels"]) + "\n\n")

        f.write("🔍 SIMILAR ISSUES\n")
        f.write("-" * 60 + "\n")
        if result["similar_issues"]:
            for s in result["similar_issues"]:
                if "error" not in s:
                    f.write(f"  #{s['number']} [{s['state'].upper()}] {s['title']}\n")
                    f.write(f"  URL: {s['url']}\n\n")
        else:
            f.write("No similar issues found.\n\n")

        f.write("💡 RECOMMENDATIONS\n")
        f.write("-" * 60 + "\n")
        f.write(result["recommendations"] + "\n\n")

        f.write("✉️  DRAFT MAINTAINER RESPONSE\n")
        f.write("-" * 60 + "\n")
        f.write(result["draft_response"] + "\n")

    print(f"\n💾 Report saved to: {filename}")
    return filename


# ── Print Output ──────────────────────────────────────────────────────────────
def print_result(result: dict):
    print("\n" + "=" * 60)
    print("📋 SUMMARY")
    print("=" * 60)
    print(result["summary"])

    print("\n" + "=" * 60)
    print(f"🏷️  CLASSIFICATION: {result['classification'].upper()}")
    print("=" * 60)

    print("\n" + "=" * 60)
    print("🔖 SUGGESTED LABELS")
    print("=" * 60)
    print(", ".join(result["suggested_labels"]))

    print("\n" + "=" * 60)
    print("🔍 SIMILAR ISSUES")
    print("=" * 60)
    if result["similar_issues"]:
        for s in result["similar_issues"]:
            if "error" not in s:
                print(f"  #{s['number']} [{s['state'].upper()}] {s['title']}")
                print(f"  🔗 {s['url']}")
    else:
        print("No similar issues found.")

    print("\n" + "=" * 60)
    print("💡 RECOMMENDATIONS")
    print("=" * 60)
    print(result["recommendations"])

    print("\n" + "=" * 60)
    print("✉️  DRAFT MAINTAINER RESPONSE")
    print("=" * 60)
    print(result["draft_response"])


# ── Build Graph ───────────────────────────────────────────────────────────────
def build_graph():
    graph = StateGraph(IssueState)

    graph.add_node("fetch_issue", fetch_issue_node)
    graph.add_node("summarize", summarize_node)
    graph.add_node("classify", classify_node)
    graph.add_node("recommend", recommend_node)
    graph.add_node("draft_response", draft_response_node)
    graph.add_node("suggest_labels", suggest_labels_node)
    graph.add_node("find_similar_issues", find_similar_issues_node)
    graph.add_node("post_to_github", post_to_github_node)

    graph.set_entry_point("fetch_issue")
    graph.add_edge("fetch_issue", "summarize")
    graph.add_edge("summarize", "classify")
    graph.add_edge("classify", "recommend")
    graph.add_edge("recommend", "draft_response")
    graph.add_edge("draft_response", "suggest_labels")
    graph.add_edge("suggest_labels", "find_similar_issues")
    graph.add_edge("find_similar_issues", "post_to_github")
    graph.add_edge("post_to_github", END)

    return graph.compile()


# ── CLI & Multi-Issue Runner ──────────────────────────────────────────────────
def run_single_issue(agent, repo_name: str, issue_number: int, post: bool, save: bool):
    print(f"\n🔍 Analyzing issue #{issue_number} in {repo_name}...")

    result = agent.invoke({
        "repo_name": repo_name,
        "issue_number": issue_number,
        "raw_issue": None,
        "summary": None,
        "classification": None,
        "recommendations": None,
        "draft_response": None,
        "suggested_labels": None,
        "similar_issues": None,
        "post_to_github": post,
    })

    print_result(result)

    if save:
        save_output_to_file(result, repo_name, issue_number)

    return result


if __name__ == "__main__":
    # ── Argument Parser (CLI) ─────────────────────────────────────────────────
    parser = argparse.ArgumentParser(
        description="GitHub Issue Automation Agent",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        "--repo", type=str,
        help="GitHub repo in owner/repo format (e.g. microsoft/vscode)"
    )
    parser.add_argument(
        "--issues", type=str,
        help="Issue number(s). Single: 100 | Multiple: 100,101,102"
    )
    parser.add_argument(
        "--post", action="store_true",
        help="Post the draft response as a comment on GitHub"
    )
    parser.add_argument(
        "--save", action="store_true",
        help="Save the output report to a .txt file"
    )

    args = parser.parse_args()

    # ── Interactive CLI if no args provided ───────────────────────────────────
    if not args.repo:
        print("=" * 60)
        print("   🤖 GitHub Issue Automation Agent")
        print("=" * 60)
        args.repo = input("\nEnter repo (e.g. microsoft/vscode): ").strip()

    if not args.issues:
        args.issues = input("Enter issue number(s) (e.g. 100 or 100,101,102): ").strip()

    if not args.post:
        post_input = input("Post response to GitHub? (y/n): ").strip().lower()
        args.post = post_input == "y"

    if not args.save:
        save_input = input("Save report to .txt file? (y/n): ").strip().lower()
        args.save = save_input == "y"

    # ── Parse issue numbers ───────────────────────────────────────────────────
    issue_numbers = [int(n.strip()) for n in args.issues.split(",")]

    # ── Build agent ───────────────────────────────────────────────────────────
    agent = build_graph()

    # ── Run for each issue ────────────────────────────────────────────────────
    for issue_num in issue_numbers:
        print("\n" + "🔄 " * 20)
        run_single_issue(agent, args.repo, issue_num, args.post, args.save)

    print("\n✅ All issues processed!")