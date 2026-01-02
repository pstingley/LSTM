"""
FIRST TIME SETUP (you only need to do these once manually if you prefer)
======================================================================

- Make sure GitHub CLI is installed:
    https://cli.github.com/

- You can log in ahead of time with:
    gh auth login

- You can set your OpenAI key ahead of time with:
    setx OPENAI_API_KEY "your_real_key_here"   (Windows)
    (then close & reopen the terminal)

This script will:
- Ensure 'openai' is installed (auto-install if missing)
- Ensure OPENAI_API_KEY exists (and can set it on Windows if missing)
- Check that 'gh' is installed and authenticated (and can launch gh auth login)
- Scan for large files:
    - Warn about files >= 50 MB
    - Auto-ignore files >= 100 MB via .gitignore
- Generate a README.md using OpenAI
- Initialize git, commit, and create/push a GitHub repo from this folder
======================================================================
"""

import os
import json
import subprocess
import sys
import site

# -------------------------------------------------
# Helpers
# -------------------------------------------------

def run(cmd, exit_on_fail=True):
    """Run a shell command, print it, optionally exit on failure."""
    print(f"→ {cmd}")
    result = subprocess.run(cmd, shell=True)
    if exit_on_fail and result.returncode != 0:
        print("❌ Command failed, aborting.")
        sys.exit(1)
    return result.returncode


def add_user_site_to_path():
    """Ensure the user site-packages dir is on sys.path."""
    try:
        user_site = site.getusersitepackages()
        if user_site and user_site not in sys.path:
            print(f"Adding user site-packages to sys.path: {user_site}")
            sys.path.append(user_site)
    except Exception as e:
        print(f"Warning: could not determine user site-packages: {e}")


# -------------------------------------------------
# Ensure OpenAI Python package is available
# -------------------------------------------------

def ensure_openai_installed():
    # First, make sure user site-packages (where pip just installed) is on sys.path
    add_user_site_to_path()

    try:
        import openai  # noqa
        return
    except ImportError:
        print("⚠️ OpenAI package not found. Installing now...")
        run(f'"{sys.executable}" -m pip install openai', exit_on_fail=True)
        print("✅ OpenAI installed.\n")

        # After install, add user site again (pip likely installed to user site)
        add_user_site_to_path()
        # Try once more; if it still fails, bail clearly
        try:
            import openai  # noqa
        except ImportError:
            print("❌ OpenAI still not importable even after installation.")
            print("This usually means Python is not seeing your user site-packages.")
            print("You can check with:")
            print('  python -c "import sys, site; print(sys.path); print(site.getusersitepackages())"')
            sys.exit(1)


ensure_openai_installed()
from openai import OpenAI  # type: ignore

AUTHOR = "Patrick Stingley"
client = OpenAI()


# -------------------------------------------------
# Ensure OPENAI_API_KEY is available
# -------------------------------------------------

def ensure_openai_key():
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return

    print("⚠️ OPENAI_API_KEY is not set in the environment.")
    resp = input("Would you like to set it now from this script? (Y/n): ").strip().lower()
    if resp == "n":
        print("Cannot continue without OPENAI_API_KEY. Exiting.")
        sys.exit(1)

    new_key = input("Paste your OpenAI API key (it will NOT be printed back): ").strip()
    if not new_key:
        print("No key provided, exiting.")
        sys.exit(1)

    # Set for current process
    os.environ["OPENAI_API_KEY"] = new_key
    print("✅ OPENAI_API_KEY set for this run.")

    # Persist on Windows using setx
    if sys.platform == "win32":
        print("Persisting OPENAI_API_KEY in your user environment via setx...")
        cmd = f'setx OPENAI_API_KEY "{new_key}"'
        run(cmd, exit_on_fail=False)
        print("✅ OPENAI_API_KEY persisted. You may need to open a new terminal next time.")
    else:
        print("NOTE: On non-Windows systems, please set OPENAI_API_KEY in your shell or .env.")


# -------------------------------------------------
# Ensure GitHub CLI is installed and authenticated
# -------------------------------------------------

def ensure_gh_ready():
    # Check gh exists
    print("Checking GitHub CLI (gh)...")
    rc = run("gh --version", exit_on_fail=False)
    if rc != 0:
        print("❌ GitHub CLI ('gh') is not installed or not on PATH.")
        print("Install from https://cli.github.com/ and try again.")
        sys.exit(1)

    # If GH_TOKEN is set, we assume auth is handled via token
    if os.getenv("GH_TOKEN"):
        print("Found GH_TOKEN in environment; using it for GitHub authentication.")
        return

    # Check gh auth status
    print("Checking GitHub authentication status...")
    rc = run("gh auth status", exit_on_fail=False)
    if rc == 0:
        print("✅ GitHub CLI is authenticated.")
        return

    print("⚠️ GitHub CLI is not authenticated.")
    resp = input("Run 'gh auth login' now? (Y/n): ").strip().lower()
    if resp == "n":
        print("Cannot continue without GitHub authentication. Exiting.")
        sys.exit(1)

    # Launch gh auth login interactively
    print("Launching 'gh auth login'... follow the prompts in this window.")
    run("gh auth login", exit_on_fail=False)

    # Re-check auth
    rc = run("gh auth status", exit_on_fail=False)
    if rc != 0:
        print("❌ Still not authenticated with GitHub after gh auth login.")
        print("Please run 'gh auth login' manually and then rerun this script.")
        sys.exit(1)

    print("✅ GitHub CLI is now authenticated.")


# -------------------------------------------------
# Large-file scanning and .gitignore updates
# -------------------------------------------------

def scan_large_files(base_dir, warn_mb=50, block_mb=100):
    """Scan for large files; return (warn_list, block_list) with (rel_path, size_bytes)."""
    warn_bytes = warn_mb * 1024 * 1024
    block_bytes = block_mb * 1024 * 1024

    warn_list = []
    block_list = []

    for root, _, files in os.walk(base_dir):
        for fname in files:
            path = os.path.join(root, fname)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            rel = os.path.relpath(path, base_dir).replace("\\", "/")
            if size >= block_bytes:
                block_list.append((rel, size))
            elif size >= warn_bytes:
                warn_list.append((rel, size))

    return warn_list, block_list


def format_size_mb(size_bytes):
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def update_gitignore(base_dir, block_list):
    """Add large files (and their top-level dirs) to .gitignore so they are not committed."""
    if not block_list:
        return

    gitignore_path = os.path.join(base_dir, ".gitignore")
    existing_lines = []
    if os.path.exists(gitignore_path):
        with open(gitignore_path, "r", encoding="utf-8", errors="ignore") as f:
            existing_lines = [line.rstrip("\n") for line in f]

    existing_set = set(existing_lines)

    new_lines = []
    new_lines.append("")
    new_lines.append("# Auto-generated ignores for large files (>= 100 MB)")

    # Add each large file
    for rel, _ in block_list:
        if rel not in existing_set:
            new_lines.append(rel)
            existing_set.add(rel)

        # Also ignore its top-level directory (e.g., imdb_dataset/)
        parts = rel.split("/")
        if len(parts) > 1:
            top_dir = parts[0] + "/"
            if top_dir not in existing_set:
                new_lines.append(top_dir)
                existing_set.add(top_dir)

    with open(gitignore_path, "a", encoding="utf-8") as f:
        for line in new_lines:
            f.write(line + "\n")

    print(f"✅ Updated .gitignore to exclude {len(block_list)} large file(s).")


def handle_large_files(base_dir):
    """Scan for large files, warn about >=50MB, auto-ignore >=100MB."""
    warn_list, block_list = scan_large_files(base_dir)

    if warn_list:
        print("\n⚠️ Files >= 50 MB detected (these are large for Git):")
        for rel, size in warn_list:
            print(f"   - {rel} ({format_size_mb(size)})")

    if block_list:
        print("\n⛔ Files >= 100 MB detected. These will be auto-ignored so GitHub doesn't reject the push:")
        for rel, size in block_list:
            print(f"   - {rel} ({format_size_mb(size)})")
        update_gitignore(base_dir, block_list)
        print("These files will remain on disk locally but will not be added to the repo.")


# -------------------------------------------------
# Summarize files for README prompt
# -------------------------------------------------

def summarize_files():
    summary = []
    files = [f for f in os.listdir(".") if f.endswith(".py") or f.endswith(".ipynb")]

    for fname in files:
        try:
            if fname.endswith(".py"):
                with open(fname, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                summary.append(f"\n### {fname}\n```python\n{content[:8000]}\n```\n")

            elif fname.endswith(".ipynb"):
                with open(fname, "r", encoding="utf-8", errors="ignore") as f:
                    nb = json.load(f)

                text = ""
                for cell in nb.get("cells", []):
                    if cell.get("cell_type") == "markdown":
                        text += "".join(cell.get("source", [])) + "\n"
                    if len(text) > 8000:
                        break

                summary.append(f"\n### {fname}\n{text[:8000]}\n")

        except Exception as e:
            summary.append(f"\n### {fname}\n(Could not read: {e})\n")

    return "\n".join(summary) if summary else "No Python or notebook files found."


# -------------------------------------------------
# Build README via OpenAI
# -------------------------------------------------

def build_readme(repo_name: str):
    sources = summarize_files()

    prompt = f"""
Write a professional, polished README.md for this repository.

Author: {AUTHOR}

Explain clearly:
- what this project is
- what the code does
- major components
- how someone might use it
- keep it friendly but professional
- include a short table of contents
- do not fabricate features
- summarize each file based on provided content

Here are the project files:

{sources}
"""

    print("🧠 Asking OpenAI to write README…")

    resp = client.chat.completions.create(
        model="gpt-4.1",
        messages=[{"role": "user", "content": prompt}],
    )

    readme = resp.choices[0].message.content

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)

    print("✅ README.md generated!")


# -------------------------------------------------
# Main
# -------------------------------------------------

def main():
    base_dir = os.getcwd()
    safe_dir = base_dir.replace("\\", "/")

    print("\n===================================")
    print(" Create GitHub Repo From This Folder")
    print("===================================\n")
    print(f"Working in:\n  {base_dir}\n")

    # Check OpenAI key
    ensure_openai_key()

    # Check gh install + auth
    ensure_gh_ready()

    repo_name = input("Enter GitHub repository name: ").strip()
    if not repo_name:
        print("Repo name required, exiting.")
        return

    vis = input("Public repo? (P=yes, anything else private): ").strip().upper()
    visibility = "--public" if vis == "P" else "--private"

    # ---------------- Git Safe Directory ----------------
    run(f'git config --global --add safe.directory "{safe_dir}"')

    # ---------------- Large-file handling ----------------
    handle_large_files(base_dir)

    # ---------------- README via OpenAI ----------------
    build_readme(repo_name)

    # ---------------- Git Init / Commit ----------------
    run("git init")
    run("git add .")
    run('git commit -m "Initial commit"')
    run("git branch -M main")

    # ---------------- GitHub Create ----------------
    cmd = f'gh repo create "{repo_name}" {visibility} --source=. --remote=origin --push'
    run(cmd)

    print("\n🎉 Done!")
    print(f"GitHub Repo should now be live as: https://github.com/YOUR_USERNAME/{repo_name}")

    input("\nPress Enter to exit...")


if __name__ == "__main__":
    main()
