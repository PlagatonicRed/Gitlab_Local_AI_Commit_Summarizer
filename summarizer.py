import gitlab
from datetime import datetime, timedelta
import subprocess
import sys
import os
import argparse


# --- CLI ARGUMENTS ---
parser = argparse.ArgumentParser(description="Summarize GitLab commits using a local LLM.")
parser.add_argument("--url", type=str, default="https://gitlab.msu.edu", help="GitLab instance URL")
parser.add_argument("--model", type=str, default="gemma", help="GitLab instance URL")
parser.add_argument("--token", type=str, required=True, help="Private access token for GitLab")
parser.add_argument("--project", type=str, required=True, help="Project ID or namespace/repo (e.g., 24857 or group/repo)")
parser.add_argument("--days", type=int, default=7, help="How many days back to fetch commits")
parser.add_argument("--style", type=str, choices=["concise", "changelog", "long"], default="long",
                    help="Summary style: concise, changelog, or long")
parser.add_argument("--out", type=str, default=None, help="Optional path to save the commit summary as a text file")
args = parser.parse_args()


# --- CONFIGURATION ---
GITLAB_URL = args.url
PRIVATE_TOKEN = args.token
PROJECT_ID = args.project
DAYS_BACK = args.days
SUMMARY_STYLE = args.style
OUTPUT_FILE = args.out

MODEL_NAME = "gemma:2b"  # lightweight model
if(args.model == "deepseek"):
    MODEL_NAME = "deepseek-llm:7b-chat"


# --- CONNECT TO GITLAB ---
gl = gitlab.Gitlab(url=GITLAB_URL, private_token=PRIVATE_TOKEN)
project = gl.projects.get(PROJECT_ID)


# --- DATE RANGE ---
since_date = (datetime.utcnow() - timedelta(days=DAYS_BACK)).isoformat()


# --- GET ALL BRANCHES ---
branches = project.branches.list(all=True)
print(f"Found {len(branches)} branches in project {PROJECT_ID}")

all_commit_logs = []

for branch in branches:
    branch_name = branch.name
    print(f"\nBranch: {branch_name}")

    commits = project.commits.list(
        ref_name=branch_name,
        since=since_date,
        all=True
    )

    if not commits:
        print("No commits found.")
        continue

    branch_log = "\n".join(
        f"- {commit.author_name} | {commit.message}"
        for commit in commits
    )
    all_commit_logs.append(f"Branch: {branch_name}\n{branch_log}")

final_commit_log = "\n\n".join(all_commit_logs)
print("\n=== All Commits (Combined) ===\n")
print(final_commit_log)


# --- PROMPT BUILDER ---
def build_prompt(commit_log: str, style: str = "concise") -> str:
    if style == "concise":
        return f"""
                You are an assistant that summarizes Git commit logs clearly and concisely.

                Commit log:
                {commit_log}

                Please produce a short summary that:
                - Groups similar changes together
                - Focuses on user-facing or important updates
                - Omits repetitive details
                - Writes in 3-5 bullet points
                """
    elif style == "changelog":
        return f"""
                You are an assistant that generates professional changelogs.

                Commit log:
                {commit_log}

                Write a changelog entry that:
                - Groups related commits
                - Uses clear section headers if applicable
                - Is written in a professional release note style
                """
    elif style == "long":
        return f"""
                You are an assistant that generates a paragraphical summary of Git commits.

                Commit log:
                {commit_log}

                Please write a short to medium length report that:
                - Begins with an overview highlighting the main new features, improvements, and significant changes.
                - Groups related commits into clear paragraphs (e.g., features, improvements, refactoring, etc.).
                - Provides a dedicated section listing ALL bug fixes, including what was fixed and by whom.
                - Clearly separates "New Features & Improvements" from "Bug Fixes".
                - Bug fixes need to be as specific as possible, include as much detail as possible
                - Evaluates the quality of commit messages:
                - Call out any vague, unprofessional, or unhelpful commit messages.
                - Identify which author wrote them and explain why the message is unhelpful (e.g., too short, unclear, lacks context).
                - Write in an organized and easily digestible style (using sections, bullet points, or short paragraphs where appropriate).
                """
    else:
        return f"Summarize these commits:\n{commit_log}"


# --- RUN LOCAL MODEL ---
def deepseek_summarize(prompt: str) -> str:
    base_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(__file__)

    ollama_path = os.path.join(base_dir, "bin", "ollama.exe") if os.name == "nt" else os.path.join(base_dir, "bin", "ollama")

    if not os.path.exists(ollama_path):
        sys.stderr.write(f"❌ Could not find Ollama binary at {ollama_path}\n")
        sys.stderr.write("👉 Did you copy ollama.exe into ./bin?\n")
        return ""

    env = os.environ.copy()
    env["OLLAMA_MODELS"] = os.path.join(base_dir, "models")

    try:
        result = subprocess.run(
            [ollama_path, "run", MODEL_NAME],
            input=prompt.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            check=True
        )
        return result.stdout.decode("utf-8").strip()

    except subprocess.CalledProcessError as e:
        sys.stderr.write("❌ Model failed to run.\n")
        sys.stderr.write(f"Error output:\n{e.stderr.decode('utf-8')}\n")
        sys.stderr.write(f"👉 Make sure the model {MODEL_NAME} exists in ./models\n")
        return ""


# --- GET SUMMARY ---
print("\n=== Commit Summary ===\n")
prompt = build_prompt(final_commit_log, SUMMARY_STYLE)
summary = deepseek_summarize(prompt)
print(summary)

# --- WRITE TO FILE IF REQUESTED ---
if OUTPUT_FILE:
    try:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            f.write(summary)
        print(f"\n✅ Summary saved to {OUTPUT_FILE}")
    except Exception as e:
        print(f"\n❌ Failed to save summary: {e}")
