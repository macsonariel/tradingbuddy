import os
from collections import defaultdict

root = r"C:\Users\moeme\repos\tradingbuddy"
exts = ('.py','.js','.ts','.jsx','.tsx','.html','.css','.md','.json')
exclude_dirs = ('\\venv\\', '\\.git\\', 'node_modules', '__pycache__')

total_lines = 0
file_count = 0
by_ext = defaultdict(int)

for dirpath, dirnames, filenames in os.walk(root):
    if any(x in dirpath for x in exclude_dirs):
        continue
    for fname in filenames:
        if fname.lower().endswith(exts):
            path = os.path.join(dirpath, fname)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                    lines = sum(1 for _ in fh)
                total_lines += lines
                file_count += 1
                by_ext[os.path.splitext(fname)[1].lower()] += lines
            except Exception:
                pass

print(total_lines)
print(f"FILES_COUNT:{file_count}")
for ext, lines in sorted(by_ext.items(), key=lambda x: -x[1]):
    print(f"{ext}: {lines}")
