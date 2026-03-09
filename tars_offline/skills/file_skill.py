"""TARS File Skill"""
import os, shutil

class FileSkill:
    def list_dir(self, path="~") -> str:
        p = os.path.expanduser(path)
        if not os.path.exists(p): return f"Path not found: {p}"
        items = os.listdir(p)
        folders = [i for i in items if os.path.isdir(os.path.join(p,i))]
        files   = [i for i in items if os.path.isfile(os.path.join(p,i))]
        return f"📁 {p}\nFolders: {', '.join(folders[:15]) or 'none'}\nFiles: {', '.join(files[:15]) or 'none'}"

    def mkdir(self, path) -> str:
        os.makedirs(os.path.expanduser(path), exist_ok=True)
        return f"Created: {path}, sir."

    def delete(self, path) -> str:
        p = os.path.expanduser(path)
        if os.path.isfile(p): os.remove(p)
        elif os.path.isdir(p): shutil.rmtree(p)
        else: return f"Not found: {path}"
        return f"Deleted: {path}, sir."

    def move(self, src, dst) -> str:
        shutil.move(os.path.expanduser(src), os.path.expanduser(dst))
        return f"Moved {src} → {dst}, sir."

    def open_file(self, path) -> str:
        os.startfile(os.path.expanduser(path))
        return f"Opened: {path}, sir."

    def search(self, query, path="~") -> str:
        base = os.path.expanduser(path)
        found = []
        for root, dirs, files in os.walk(base):
            for f in files:
                if query.lower() in f.lower():
                    found.append(os.path.join(root,f))
                if len(found) >= 15: break
            if len(found) >= 15: break
        return f"Found {len(found)} file(s):\n" + "\n".join(found) if found else f"No files matching '{query}', sir."
