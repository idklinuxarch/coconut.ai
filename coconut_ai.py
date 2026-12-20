import json
import os
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

APP_DIR = os.path.join(os.getenv("APPDATA") or os.path.expanduser("~"), "CoconutAI")
os.makedirs(APP_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(APP_DIR, "settings.json")
HISTORY_PATH = os.path.join(APP_DIR, "history.json")

DEFAULT_URL = "https://YOUR-SPACE-NAME.hf.space"

def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

class CoconutApp:
    def __init__(self, root):
        self.root = root
        self.root.title("COCONUT AI")
        self.root.geometry("850x650")
        self.root.minsize(600, 450)
        self.root.configure(bg="#111318")
        self.config = load_json(CONFIG_PATH, {"server_url": DEFAULT_URL})
        self.history = load_json(HISTORY_PATH, [])
        self.busy = False

        header = tk.Frame(root, bg="#191d25", padx=18, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="🥥 COCONUT AI", bg="#191d25", fg="#ffffff",
                 font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Button(header, text="Server settings", command=self.settings,
                  bg="#303846", fg="white", relief="flat", padx=12, pady=7).pack(side="right")

        self.status = tk.Label(root, text="Connect to your cloud Space in Server settings.",
                               bg="#111318", fg="#aab3c2", anchor="w", padx=18, pady=8)
        self.status.pack(fill="x")

        self.chat = tk.Text(root, bg="#171b22", fg="#e8edf5", insertbackground="white",
                            font=("Segoe UI", 11), wrap="word", padx=16, pady=14,
                            relief="flat", state="disabled")
        self.chat.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.chat.tag_configure("user", foreground="#8fc7ff", font=("Segoe UI", 11, "bold"))
        self.chat.tag_configure("assistant", foreground="#a7e3b1", font=("Segoe UI", 11, "bold"))
        self.chat.tag_configure("body", foreground="#e8edf5")
        self.chat.tag_configure("error", foreground="#ff9b9b")

        bottom = tk.Frame(root, bg="#111318", padx=14, pady=12)
        bottom.pack(fill="x")
        self.entry = tk.Text(bottom, height=3, bg="#202631", fg="white",
                             insertbackground="white", font=("Segoe UI", 11),
                             wrap="word", relief="flat", padx=10, pady=9)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Control-Return>", self.send_event)
        self.send_btn = tk.Button(bottom, text="Send", command=self.send,
                                  bg="#d97706", fg="white", activebackground="#b96305",
                                  relief="flat", font=("Segoe UI", 10, "bold"),
                                  padx=22, pady=12)
        self.send_btn.pack(side="right")

        for item in self.history:
            self.add_message(item.get("role", "assistant"), item.get("content", ""), save=False)

    def add_message(self, role, content, save=True):
        self.chat.configure(state="normal")
        tag = "user" if role == "user" else "assistant"
        label = "YOU" if role == "user" else "COCONUT AI"
        self.chat.insert("end", label + "\n", tag)
        self.chat.insert("end", content.strip() + "\n\n", "body")
        self.chat.configure(state="disabled")
        self.chat.see("end")
        if save:
            self.history.append({"role": role, "content": content})
            save_json(HISTORY_PATH, self.history[-100:])

    def settings(self):
        current = self.config.get("server_url", DEFAULT_URL)
        value = simpledialog.askstring(
            "Cloud server",
            "Paste your public Hugging Face Space URL (example: https://name-space.hf.space):",
            initialvalue=current, parent=self.root
        )
        if value is not None:
            value = value.strip().rstrip("/")
            if not value.startswith("https://"):
                messagebox.showerror("Invalid URL", "Please use your HTTPS Hugging Face Space URL.")
                return
            self.config["server_url"] = value
            save_json(CONFIG_PATH, self.config)
            self.status.config(text="Cloud server: " + value)

    def send_event(self, event):
        self.send()
        return "break"

    def send(self):
        if self.busy:
            return
        message = self.entry.get("1.0", "end").strip()
        if not message:
            return
        server = self.config.get("server_url", DEFAULT_URL)
        if "YOUR-SPACE-NAME" in server:
            self.settings()
            server = self.config.get("server_url", DEFAULT_URL)
            if "YOUR-SPACE-NAME" in server:
                return

        self.entry.delete("1.0", "end")
        self.add_message("user", message)
        self.busy = True
        self.send_btn.configure(state="disabled", text="Thinking…")
        self.status.configure(text="Connecting to cloud AI…")
        threading.Thread(target=self.request_answer, args=(server, message), daemon=True).start()

    def request_answer(self, server, message):
        try:
            payload = json.dumps({"message": message}).encode("utf-8")
            req = Request(server + "/chat", data=payload,
                          headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(req, timeout=180) as response:
                data = json.loads(response.read().decode("utf-8"))
            answer = data.get("response", "The server returned no response.")
            self.root.after(0, self.finish, answer, None)
        except HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")[:500]
            self.root.after(0, self.finish, None, f"Server error {e.code}: {detail}")
        except (URLError, TimeoutError, OSError) as e:
            self.root.after(0, self.finish, None,
                            "Could not reach the cloud server. Check the Space URL and make sure it has finished starting.\n" + str(e))
        except Exception as e:
            self.root.after(0, self.finish, None, str(e))

    def finish(self, answer, error):
        self.busy = False
        self.send_btn.configure(state="normal", text="Send")
        if error:
            self.status.configure(text="Connection problem")
            self.add_message("assistant", error)
            return
        self.status.configure(text="Connected • Cloud model response received")
        self.add_message("assistant", answer)

if __name__ == "__main__":
    root = tk.Tk()
    app = CoconutApp(root)
    root.mainloop()
