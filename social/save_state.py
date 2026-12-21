"""Commit and push state files without losing what another workflow saved meanwhile.

Usage: python social/save_state.py "commit message" file [file ...]

JSON files holding a dict (posted.json) are merged key-by-key with the copy on
origin/main, so a photo run and a reel run finishing at the same moment both
keep their entries. Text files holding a date keep the later of the two dates.
(Before this, `git pull --rebase -X theirs` let one run overwrite the other's
posted.json, which made the next night post the same pattern again.)
"""
import json, subprocess, sys, time

def git(*a, check=True):
    return subprocess.run(["git", *a], check=check, capture_output=True, text=True)

def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None

def merge(path, mine, theirs):
    if theirs is None:
        return mine
    if mine is None:
        return theirs
    if path.endswith(".json"):
        a, b = json.loads(theirs), json.loads(mine)
        if isinstance(a, dict) and isinstance(b, dict):
            a.update(b)
            return json.dumps(a, indent=1, ensure_ascii=False) + "\n"
        return mine
    return max(mine.strip(), theirs.strip()) + "\n"  # ISO dates: later one wins

def main():
    msg, files = sys.argv[1], sys.argv[2:]
    if not git("status", "--porcelain", *files).stdout.strip():
        print("Nothing new to save."); return
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    mine = {f: read(f) for f in files}
    for i in range(1, 7):
        git("fetch", "-q", "origin", "main")
        git("reset", "-q", "--hard", "origin/main")
        for f in files:
            theirs = read(f)
            out = merge(f, mine[f], theirs)
            if out is not None:
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write(out)
        if not git("status", "--porcelain", *files).stdout.strip():
            print("Already saved."); return
        git("add", *files)
        git("commit", "-q", "-m", msg)
        if git("push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            print("Saved."); return
        print(f"push failed, retry {i}"); time.sleep(i * 5)
    print("::error::Could not save state"); sys.exit(1)

if __name__ == "__main__":
    main()
