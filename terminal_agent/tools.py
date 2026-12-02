"""5 real terminal tools (they only work inside workspace/), 100 fake ones, and a word search over all of them."""
import os, re

FOLDER = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.join(FOLDER, "workspace")
CONTEXT = 2048  # the whole conversation the model sees must fit in this many characters
LIMIT = 512     # the most characters one tool output can take up


def fit(text, limit=LIMIT):
    """Cut text down to the limit."""
    return text if len(text) <= limit else text[:limit - 14] + "\n(cut off...)"


def inside(path):
    """Turn a path into a full path, but refuse anything outside workspace/."""
    full = os.path.abspath(os.path.join(WORKSPACE, path))
    if full != WORKSPACE and not full.startswith(WORKSPACE + os.sep):
        raise ValueError("path must stay inside the workspace")
    return full


# ---------- the 5 real tools ----------

def list_files(folder="."):
    full = inside(folder)
    names = [name + "/" if os.path.isdir(os.path.join(full, name)) else name for name in sorted(os.listdir(full))]
    return "\n".join(names) or "(empty folder)"


def read_file(path):
    with open(inside(path), encoding="utf-8") as f:
        return f.read()


def write_file(path, text):
    with open(inside(path), "w", encoding="utf-8") as f:
        f.write(text)
    return f"wrote {len(text)} characters to {path}"


def make_folder(path):
    os.makedirs(inside(path), exist_ok=True)
    return f"created folder {path}"


def find_text(text):
    hits = []
    for root, folders, files in os.walk(WORKSPACE):
        for name in sorted(files):
            full = os.path.join(root, name)
            path = os.path.relpath(full, WORKSPACE).replace(os.sep, "/")
            with open(full, encoding="utf-8", errors="ignore") as f:
                for number, line in enumerate(f, start=1):
                    if text.lower() in line.lower():
                        hits.append(f"{path}:{number}: {line.strip()[:80]}")
    return "\n".join(hits) or "no file contains that text"


REAL = {
    "list_files": (list_files, "list_files(folder): List the files and folders in a folder. Folders end with /."),
    "read_file": (read_file, "read_file(path): Read a text file and show what is in it."),
    "write_file": (write_file, "write_file(path, text): Write text to a file. Replaces what was there."),
    "make_folder": (make_folder, "make_folder(path): Create a new folder."),
    "find_text": (find_text, "find_text(text): Find lines containing some text in all files. Shows file:line."),
}

# ---------- 100 fake tools ----------

FAKE = {}
for verb in ["show", "kill", "restart", "compress", "encrypt"]:
    for thing in ["process", "docker container", "git branch", "ssh key", "cron job",
                  "disk usage report", "network port", "env variable", "log file", "package",
                  "service", "user account", "firewall rule", "backup", "symlink",
                  "file permission", "archive", "shell alias", "system update", "text file"]:
        name = verb + "_" + thing.replace(" ", "_")
        FAKE[name] = f"{name}(name): {verb.capitalize()} a {thing}."

# Every tool's one-line description, sorted by name
ALL = dict(sorted({**{name: line for name, (fn, line) in REAL.items()}, **FAKE}.items()))


def all_tools_text():
    return "\n".join(ALL.values())


def run_tool(name, args):
    if name in REAL:
        try:
            return fit(str(REAL[name][0](**args)))
        except Exception as error:
            return f"Error: {error}"
    if name in FAKE:
        return f"Error: {name} is not available on this machine."
    return f"Error: there is no tool called {name}. Use search_tools to find one."


# ---------- search ----------

SKIP = {"a", "an", "the", "to", "of", "in", "on", "for", "and", "or", "it", "is", "what", "which"}


def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower().replace("_", " "))) - SKIP


def search(query, top=5):
    """Return the descriptions of the tools that share the most words with the query."""
    query_words = words(query)
    scored = [(len(query_words & words(line)), line) for line in ALL.values()]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [line for score, line in scored[:top] if score > 0]
