"""Whether a pull request may give a name to a key: the GitHub account of that name has to show the same fingerprint."""
import json, os, re, sys, tomllib, urllib.error, urllib.request
from pathlib import Path

NAME = re.compile(r"[a-z](?:[a-z0-9-]{0,62}[a-z0-9])?")
PRINT = re.compile(r"sha256:[0-9a-f]{64}")
class Wrong(Exception): pass

def get(url, token=None, kind="application/vnd.github+json"):
    """What is there, or None if nothing is."""
    r = urllib.request.Request(url, headers={"accept": kind, "user-agent": "sprint-index"})
    if token: r.add_unredirected_header("authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=20) as a: return a.read(1 << 20)
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise

# The same as in registry/src/names.sprint.
def shape(n):
    n = n.replace("-", "")
    for a, b in [("rn", "m"), ("vv", "w"), ("0", "o"), ("1", "l"), ("i", "l"), ("5", "s"), ("2", "z")]: n = n.replace(a, b)
    return n
def slip(a, b):
    """One letter more, less or other, or two that changed places."""
    if len(a) > len(b): a, b = b, a
    i = next((i for i in range(len(a)) if a[i] != b[i]), len(a))
    if len(a) != len(b): return len(b) - len(a) == 1 and a[i:] == b[i + 1:]
    return a[i + 1:] == b[i + 1:] or a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]
def near(a, b): return a != b and (shape(a) == shape(b) or min(len(a), len(b)) >= 4 and slip(a, b))

def read(text):
    try: t = tomllib.loads(text)
    except tomllib.TOMLDecodeError as e: raise Wrong(f"the file is not TOML: {e}")
    if set(t) != {"key", "github_id"}: raise Wrong("the file has `key` and `github_id`, and nothing else")
    if not isinstance(t["key"], str) or not PRINT.fullmatch(t["key"]): raise Wrong("`key` is the fingerprint, `sha256:` and 64 digits")
    if type(t["github_id"]) is not int: raise Wrong("`github_id` is a number")
    return t

def check(files, content, before, owners, account, shown):
    """`files` as GitHub lists them; `content` and `before` give the text of a file; `owners` are there already;
    `account` and `shown` ask GitHub. Returns what to tell those who merge."""
    if not any(f["filename"].startswith("owners/") or f.get("previous_filename", "").startswith("owners/") for f in files): return "no owner is changed: somebody has to read this one"
    if len(files) != 1: raise Wrong("a pull request for an owner changes one file and nothing else")
    f = files[0]; path = f["filename"]
    if f["status"] not in ("added", "modified"): raise Wrong("an owner is added or changed, not removed or renamed")
    name = path.removeprefix("owners/").removesuffix(".toml")
    if path != f"owners/{name}.toml" or not NAME.fullmatch(name): raise Wrong(f"`{path}` is not `owners/NAME.toml` with small letters, digits and `-`")
    new = read(content(path))
    if f["status"] == "modified" and read(before(path))["github_id"] != new["github_id"]: raise Wrong("this name belongs to another GitHub account")
    who = account(name)
    if who is None or who["login"].lower() != name: raise Wrong(f"there is no GitHub account `{name}`")
    if who["id"] != new["github_id"]: raise Wrong(f"the `github_id` of `{name}` is {who['id']}")
    said = shown(name)
    if said is None: raise Wrong(f"github.com/{name}/sprint-key has no file `fingerprint`, or is not public")
    if said.strip() != new["key"]: raise Wrong(f"github.com/{name}/sprint-key shows another fingerprint")
    if f["status"] == "modified": return f"`{name}` REPLACES ITS KEY. The account agrees, but ask the owner on another way too"
    if like := sorted(o for o in owners if near(o, name)): raise Wrong(f"`{name}` could be taken for `{like[0]}`, which is there already")
    return f"`{name}` is new, and the account agrees"

def main():
    api, repo, token = "https://api.github.com", os.environ["REPO"], os.environ["GITHUB_TOKEN"]
    files = json.loads(get(f"{api}/repos/{repo}/pulls/{int(os.environ['PULL'])}/files?per_page=100", token))
    text = lambda b: None if b is None else b.decode(errors="replace")
    def account(n): a = get(f"{api}/users/{n}", token); return a and json.loads(a)
    try:
        print(check(files,
            lambda p: text(get(f"{api}/repos/{repo}/contents/{p}?ref={os.environ['HEAD']}", token, "application/vnd.github.raw+json")) or "",
            lambda p: Path(p).read_text(),
            [p.stem for p in Path("owners").glob("*.toml")],
            account,
            lambda n: text(get(f"https://raw.githubusercontent.com/{n}/sprint-key/HEAD/fingerprint"))))
    except Wrong as e: sys.exit(f"{e}")
if __name__ == "__main__": main()
