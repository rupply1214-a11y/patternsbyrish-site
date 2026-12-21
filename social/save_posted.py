"""Save posted.json / last_*.txt without losing what another run saved meanwhile.

The old way (git pull --rebase -X theirs) let a run that started earlier overwrite
the newer posted.json, so a post lost its "posted" mark and went out again the next night.
This merges instead: every key from both versions is kept, and each last_*.txt keeps the later date.

Usage: python social/save_posted.py "commit message" file1 [file2 ...]
"""
import json, os, subprocess, sys, time

def run(*a, check=True):
    return subprocess.run(a, check=check, capture_output=True, text=True)

def remote(path):
    r = run("git", "show", f"origin/main:{path}", check=False)
    return r.stdout if r.returncode == 0 else None

def main():
    msg, files = sys.argv[1], sys.argv[2:]
    mine = {f: open(f, encoding="utf-8").read() for f in files if os.path.exists(f)}
    run("git", "config", "user.name", "github-actions[bot]")
    run("git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    for i in range(1, 6):
        run("git", "fetch", "-q", "origin", "main")
        run("git", "reset", "-q", "--hard", "origin/main")
        for f, text in mine.items():
            theirs = remote(f)
            if f.endswith(".json"):
                merged = json.loads(theirs) if theirs else {}
                merged.update(json.loads(text))
                out = json.dumps(merged, indent=1, ensure_ascii=False)
            else:
                vals = [v.strip() for v in (text, theirs or "") if v and v.strip()]
                out = max(vals) + "\n" if vals else text
            with open(f, "w", encoding="utf-8") as fh:
                fh.write(out)
        if not run("git", "status", "--porcelain", *mine).stdout.strip():
            print("Nothing new to save.")
            return
        run("git", "add", *mine)
        run("git", "commit", "-q", "-m", msg)
        if run("git", "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            print("Saved.")
            return
        print(f"push failed, retry {i}")
        time.sleep(i * 5)
    sys.exit("::error::Could not save posted files")

if __name__ == "__main__":
    main()
