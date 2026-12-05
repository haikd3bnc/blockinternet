import ctypes
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

PREFIX = "[AppBlocker] "
CREATION_FLAGS = subprocess.CREATE_NO_WINDOW


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def run_as_admin():
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, f'"{os.path.abspath(__file__)}"', None, 1
    )
    sys.exit()


def run_cmd(cmd):
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        creationflags=CREATION_FLAGS,
    )


def block_exe(exe_path):
    exe_path = os.path.normpath(exe_path)
    app_name = os.path.basename(exe_path)
    for direction, tag in [("out", "Out"), ("in", "In")]:
        rule_name = f"{PREFIX}{app_name} ({tag})"
        run_cmd([
            "netsh", "advfirewall", "firewall", "add", "rule",
            f"name={rule_name}",
            f"dir={direction}",
            "action=block",
            f"program={exe_path}",
            "enable=yes",
        ])


def unblock_app(app_name):
    for tag in ("Out", "In"):
        rule_name = f"{PREFIX}{app_name} ({tag})"
        run_cmd([
            "netsh", "advfirewall", "firewall", "delete", "rule",
            f"name={rule_name}",
        ])


def get_blocked_apps():
    ps_cmd = (
        'Get-NetFirewallRule -DisplayName "[AppBlocker]*" '
        '| Select-Object -ExpandProperty DisplayName'
    )
    res = run_cmd(["powershell", "-NoProfile", "-Command", ps_cmd])
    apps = set()
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.startswith(PREFIX):
            name = line[len(PREFIX):]
            for suffix in (" (Out)", " (In)"):
                if name.endswith(suffix):
                    name = name[:-len(suffix)]
            apps.add(name)
    return sorted(apps)


class AppBlockerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("App Network Blocker")
        self.root.geometry("460x380")
        self.root.resizable(False, False)

        btn_frame = tk.Frame(root, pady=12)
        btn_frame.pack(fill="x", padx=12)

        tk.Button(
            btn_frame, text="Chặn file .exe", width=18,
            bg="#d9534f", fg="white", command=self.pick_file
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            btn_frame, text="Chặn cả thư mục", width=18,
            bg="#f0ad4e", fg="white", command=self.pick_folder
        ).pack(side="left")

        tk.Label(root, text="Danh sách ứng dụng đang bị chặn:").pack(anchor="w", padx=12)

        self.listbox = tk.Listbox(root, height=13, selectmode="extended")
        self.listbox.pack(fill="both", expand=True, padx=12, pady=6)

        bottom_frame = tk.Frame(root, pady=10)
        bottom_frame.pack(fill="x", padx=12)

        tk.Button(
            bottom_frame, text="Mở lại mạng (Unblock)", width=22,
            bg="#5cb85c", fg="white", command=self.unblock_selected
        ).pack(side="left")

        tk.Button(
            bottom_frame, text="Làm mới", width=12,
            command=self.refresh_list
        ).pack(side="right")

        self.refresh_list()

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for app in get_blocked_apps():
            self.listbox.insert(tk.END, app)

    def pick_file(self):
        path = filedialog.askopenfilename(
            title="Chọn file .exe cần chặn",
            filetypes=[("Executable files", "*.exe")],
        )
        if path:
            block_exe(path)
            self.refresh_list()
            messagebox.showinfo("Thành công", f"Đã chặn mạng: {os.path.basename(path)}")

    def pick_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục chứa app cần chặn")
        if not folder:
            return
        count = 0
        for root_dir, _, files in os.walk(folder):
            for f in files:
                if f.lower().endswith(".exe"):
                    block_exe(os.path.join(root_dir, f))
                    count += 1
        self.refresh_list()
        messagebox.showinfo("Thành công", f"Đã chặn {count} file .exe trong thư mục.")

    def unblock_selected(self):
        selected = [self.listbox.get(i) for i in self.listbox.curselection()]
        if not selected:
            messagebox.showwarning("Chưa chọn", "Hãy chọn ít nhất 1 ứng dụng trong danh sách.")
            return
        for app in selected:
            unblock_app(app)
        self.refresh_list()
        messagebox.showinfo("Thành công", f"Đã mở lại mạng cho {len(selected)} ứng dụng.")


if __name__ == "__main__":
    if not is_admin():
        run_as_admin()
    root = tk.Tk()
    AppBlockerGUI(root)
    root.mainloop()
