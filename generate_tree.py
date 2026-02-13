import os

def should_include_dir(name):
    excludes = ['node_modules', '__pycache__', '.orb-assistant', '.venv', '.vscode', 'runlogs', '.git', 'tests', 'results']
    return name not in excludes

def should_include_file(name):
    if name.startswith('test_'):
        return False
    ext = os.path.splitext(name)[1]
    if ext in ['.py', '.js', '.json', '.md', '.txt', '.html', '.css']:
        # check if 64 hex json
        base = os.path.splitext(name)[0]
        if len(base) == 64 and all(c in '0123456789abcdefABCDEF' for c in base):
            return False
        return True
    return False

def print_tree(path, prefix=""):
    items = []
    try:
        for item in os.listdir(path):
            full_path = os.path.join(path, item)
            if os.path.isdir(full_path) and should_include_dir(item):
                items.append((item, True))
            elif os.path.isfile(full_path) and should_include_file(item):
                items.append((item, False))
    except PermissionError:
        return
    items.sort(key=lambda x: (not x[1], x[0]))  # dirs first
    for i, (item, is_dir) in enumerate(items):
        is_last = i == len(items) - 1
        connector = "└── " if is_last else "├── "
        print(prefix + connector + item)
        if is_dir:
            extension = "    " if is_last else "│   "
            print_tree(os.path.join(path, item), prefix + extension)

with open('folder_tree.txt', 'w') as f:
    import sys
    old_stdout = sys.stdout
    sys.stdout = f
    print(".")
    print_tree(".")
    sys.stdout = old_stdout