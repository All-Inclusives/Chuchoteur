"""Interface Chuchoteur - compacte, charte orange #ED7203."""
from __future__ import annotations

import ctypes
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageTk

from . import __version__, config

BG = "#F7F6F4"
SIDEBAR = "#FFFFFF"
CARD = "#FFFFFF"
BORDER = "#E7E5E4"
TEXT = "#1C1917"
MUTED = "#78716C"
ACCENT = "#ED7203"
ACCENT_DARK = "#C95F00"
ACCENT_SOFT = "#FFF1E5"
GREEN = "#10B981"
RED = "#DC2626"
TRACK = "#D6D3D1"
SOFT = "#FAFAF9"

FONT = "Segoe UI"


def _font(size: int = 9, weight: str = "normal"):
    return (FONT, size, weight)


def _switch_image(on: bool) -> ImageTk.PhotoImage:
    scale = 4
    width, height = 46, 24
    image = Image.new("RGBA", (width * scale, height * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    track = (237, 114, 3, 255) if on else (214, 211, 209, 255)
    draw.rounded_rectangle((0, 0, width * scale - 1, height * scale - 1),
                           radius=height * scale // 2, fill=track)
    radius = height * scale // 2 - 3 * scale
    center_x = width * scale - height * scale // 2 if on else height * scale // 2
    center_y = height * scale // 2
    draw.ellipse((center_x - radius, center_y - radius,
                  center_x + radius, center_y + radius), fill=(255, 255, 255, 255))
    return ImageTk.PhotoImage(image.resize((width, height), Image.LANCZOS))


class Switch(tk.Label):
    _images: dict[bool, ImageTk.PhotoImage] | None = None

    def __init__(self, parent, value: bool = False, command=None):
        if Switch._images is None:
            Switch._images = {False: _switch_image(False), True: _switch_image(True)}
        self.value = bool(value)
        self.command = command
        super().__init__(parent, image=Switch._images[self.value], bg=CARD,
                         bd=0, cursor="hand2")
        self.bind("<Button-1>", self._toggle)

    def _toggle(self, _event=None) -> None:
        self.value = not self.value
        self.configure(image=Switch._images[self.value])
        if self.command:
            self.command(self.value)


def _card(parent) -> tk.Frame:
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)


def _text(parent, height: int = 4) -> tk.Text:
    widget = tk.Text(parent, height=height, wrap="word", relief="flat", bd=0,
                     bg=SOFT, fg=TEXT, font=_font(9), padx=9, pady=7,
                     insertbackground=TEXT, highlightthickness=0)
    widget.configure(state="disabled")
    return widget


def _set_text(widget: tk.Text, value: str) -> None:
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", value)
    widget.configure(state="disabled")


class ChuchoteurUI:
    def __init__(self, app):
        self.app = app
        self.root = tk.Tk()
        self.root.title("Chuchoteur")
        self.root.geometry("940x600")
        self.root.minsize(860, 540)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        self.views: dict[str, tk.Frame] = {}
        self.nav_rows: dict[str, tuple[tk.Frame, tk.Label, tk.Label]] = {}
        self._build()
        self._set_window_icon()
        self._set_titlebar_color()
        self.root.after(150, self._poll)
        self.refresh_refusals()
        self.refresh_journal()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        self._build_sidebar()
        self.body = tk.Frame(self.root, bg=BG)
        self.body.pack(side="left", fill="both", expand=True)
        self.views["overview"] = self._build_overview()
        self.views["reading"] = self._build_reading()
        self.views["refusals"] = self._build_refusals()
        self.views["journal"] = self._build_journal()
        self.show_view("overview")

    def _build_sidebar(self) -> None:
        side = tk.Frame(self.root, bg=SIDEBAR, width=200)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Frame(side, bg=BORDER, width=1).pack(side="right", fill="y")

        logo = tk.Canvas(side, width=48, height=48, bg=SIDEBAR, highlightthickness=0)
        logo.pack(anchor="w", padx=18, pady=(18, 8))
        logo_path = config.APP_DIR / "Assets" / "chuchoteur-48.png"
        try:
            self._logo_photo = ImageTk.PhotoImage(Image.open(logo_path).convert("RGBA"))
            logo.create_image(24, 24, image=self._logo_photo)
        except Exception:
            logo.create_oval(1, 1, 47, 47, fill=ACCENT, outline="")
            logo.create_text(24, 24, text="C", fill="white", font=(FONT, 18, "bold"))

        tk.Label(side, text="Chuchoteur", bg=SIDEBAR, fg=TEXT,
                 font=_font(13, "bold")).pack(anchor="w", padx=20)
        tk.Label(side, text="Lecture assistée", bg=SIDEBAR, fg=MUTED,
                 font=_font(8)).pack(anchor="w", padx=20, pady=(1, 16))

        self._nav(side, "Vue d'ensemble", "◉", "overview")
        self._nav(side, "Dernière lecture", "▤", "reading")
        self._nav(side, "Formules refusées", "⚠", "refusals")
        self._nav(side, "Journal", "≡", "journal")

        tk.Frame(side, bg=SIDEBAR).pack(fill="both", expand=True)
        tk.Label(side, text=f"Version {__version__}", bg=SIDEBAR, fg=MUTED,
                 font=_font(7)).pack(anchor="w", padx=20, pady=3)
        tk.Button(side, text="Quitter", command=self.app.quit, relief="flat",
                  bg=SIDEBAR, fg=MUTED, activebackground=ACCENT_SOFT,
                  activeforeground=ACCENT, font=_font(8), bd=0,
                  cursor="hand2").pack(anchor="w", padx=15, pady=(0, 14))

    def _nav(self, parent, text: str, icon: str, view: str) -> None:
        row = tk.Frame(parent, bg=SIDEBAR, cursor="hand2")
        row.pack(fill="x", padx=10, pady=1)
        icon_label = tk.Label(row, text=icon, bg=SIDEBAR, fg=MUTED, font=_font(10), width=2)
        icon_label.pack(side="left", padx=(8, 1), pady=8)
        label = tk.Label(row, text=text, bg=SIDEBAR, fg=TEXT, font=_font(9), anchor="w")
        label.pack(side="left", fill="x", expand=True, pady=8)
        self.nav_rows[view] = (row, icon_label, label)
        for widget in (row, icon_label, label):
            widget.bind("<Button-1>", lambda _e, v=view: self.show_view(v))

    def _header(self, parent, title: str, subtitle: str) -> None:
        tk.Label(parent, text=title, bg=BG, fg=TEXT,
                 font=_font(18, "bold")).pack(anchor="w", padx=24, pady=(20, 0))
        tk.Label(parent, text=subtitle, bg=BG, fg=MUTED,
                 font=_font(8)).pack(anchor="w", padx=24, pady=(2, 12))

    def _build_overview(self) -> tk.Frame:
        view = tk.Frame(self.body, bg=BG)
        self._header(view, "Vue d'ensemble",
                     "L'outil lit la sélection. Voici son état et ses réglages rapides.")

        status = _card(view)
        status.pack(fill="x", padx=24, pady=(0, 12))
        inner = tk.Frame(status, bg=CARD)
        inner.pack(fill="x", padx=14, pady=11)
        dot = tk.Canvas(inner, width=10, height=10, bg=CARD, highlightthickness=0)
        dot.pack(side="left")
        dot.create_oval(1, 1, 9, 9, fill=GREEN, outline="")
        tk.Label(inner, text="Chuchoteur est actif", bg=CARD, fg=TEXT,
                 font=_font(10, "bold")).pack(side="left", padx=8)
        tk.Label(inner, text=f"{self.app.settings['hotkey'].upper()}  ·  local  ·  hors connexion",
                 bg=CARD, fg=MUTED, font=_font(8)).pack(side="left", padx=6)
        tk.Label(inner, text="Actif", bg="#ECFDF5", fg=GREEN,
                 font=_font(8, "bold"), padx=8, pady=2).pack(side="right")

        grid = tk.Frame(view, bg=BG)
        grid.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        grid.grid_columnconfigure(0, weight=1, uniform="col")
        grid.grid_columnconfigure(1, weight=1, uniform="col")

        actions = _card(grid)
        actions.grid(row=0, column=0, sticky="new", padx=(0, 6))
        tk.Label(actions, text="Commandes", bg=CARD, fg=TEXT,
                 font=_font(11, "bold")).pack(anchor="w", padx=14, pady=(12, 8))
        self._button(actions, "Lire la sélection",
                     lambda: threading.Thread(target=self.app.read, daemon=True).start(),
                     primary=True)
        self._button(actions, "Tester la voix", self.app.test_voice)
        self._button(actions, "Arrêter la lecture", self.app.player.stop)
        tk.Label(actions, text="Sélectionne du texte puis Ctrl+Alt+F9", bg=CARD,
                 fg=MUTED, font=_font(8)).pack(anchor="w", padx=14, pady=(2, 12))

        settings = _card(grid)
        settings.grid(row=0, column=1, sticky="new", padx=(6, 0))
        tk.Label(settings, text="Réglages rapides", bg=CARD, fg=TEXT,
                 font=_font(11, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        self._switch_row(settings, "Mode science",
                         "Suppose qu'un exposant perdu (AB2) est un carré.",
                         self._get_science, self._set_science)
        self._switch_row(settings, "Journaliser le texte",
                         "Écrit le texte envoyé au moteur dans le journal.",
                         self._get_logtext, self._set_logtext)
        self._switch_row(settings, "Annonce au démarrage",
                         "Dit « Chuchoteur prêt » au lancement.",
                         self._get_announce, self._set_announce)
        tk.Button(settings, text="Voir les formules refusées  →",
                  command=lambda: self.show_view("refusals"),
                  relief="flat", bd=0, bg=CARD, fg=ACCENT, font=_font(8, "bold"),
                  cursor="hand2").pack(anchor="w", padx=14, pady=(4, 10))
        return view

    def _build_reading(self) -> tk.Frame:
        view = tk.Frame(self.body, bg=BG)
        self._header(view, "Dernière lecture",
                     "Ce qui a été capturé, ce qui a été envoyé au moteur, et les messages annexes.")

        card = _card(view)
        card.pack(fill="x", padx=24, pady=(0, 18))
        head = tk.Frame(card, bg=CARD)
        head.pack(fill="x", padx=14, pady=(10, 2))
        tk.Label(head, text="Sélection", bg=CARD, fg=MUTED,
                 font=_font(8, "bold")).pack(side="left")
        self.time_label = tk.Label(head, text="—", bg=CARD, fg=MUTED, font=_font(8))
        self.time_label.pack(side="right")
        self.raw_text = _text(card, 5)
        self.raw_text.pack(fill="x", padx=14, pady=(2, 8))

        tk.Label(card, text="Envoyé au moteur", bg=CARD, fg=MUTED,
                 font=_font(8, "bold")).pack(anchor="w", padx=14)
        self.norm_text = _text(card, 6)
        self.norm_text.pack(fill="x", padx=14, pady=(2, 8))

        tk.Label(card, text="Messages annexes", bg=CARD, fg=MUTED,
                 font=_font(8, "bold")).pack(anchor="w", padx=14)
        self.annex = tk.Frame(card, bg=CARD)
        self.annex.pack(fill="x", padx=14, pady=(3, 10))
        self._set_annex([])
        return view

    def _build_refusals(self) -> tk.Frame:
        view = tk.Frame(self.body, bg=BG)
        self._header(view, "Formules non prises en charge",
                     "Ce que l'outil n'a pas lu, et pourquoi. À montrer à l'enseignant.")

        card = _card(view)
        card.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        bar = tk.Frame(card, bg=CARD)
        bar.pack(fill="x", padx=14, pady=9)
        tk.Label(bar, text="Journal des refus", bg=CARD, fg=TEXT,
                 font=_font(9, "bold")).pack(side="left")
        tk.Button(bar, text="Ouvrir le fichier", command=self.app.open_refusals,
                  relief="flat", bd=0, bg=CARD, fg=ACCENT, font=_font(8, "bold"),
                  cursor="hand2").pack(side="right")
        tk.Button(bar, text="Rafraîchir", command=self.refresh_refusals,
                  relief="flat", bd=0, bg=CARD, fg=MUTED, font=_font(8),
                  cursor="hand2").pack(side="right", padx=8)
        self.refusals_text = _text(card, 14)
        self.refusals_text.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        return view

    def _build_journal(self) -> tk.Frame:
        view = tk.Frame(self.body, bg=BG)
        self._header(view, "Journal",
                     "Les dernières lignes du journal de l'application.")

        card = _card(view)
        card.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        bar = tk.Frame(card, bg=CARD)
        bar.pack(fill="x", padx=14, pady=9)
        tk.Label(bar, text="chuchoteur.log", bg=CARD, fg=TEXT,
                 font=_font(9, "bold")).pack(side="left")
        tk.Button(bar, text="Ouvrir le dossier", command=self.app.open_logs,
                  relief="flat", bd=0, bg=CARD, fg=ACCENT, font=_font(8, "bold"),
                  cursor="hand2").pack(side="right")
        tk.Button(bar, text="Rafraîchir", command=self.refresh_journal,
                  relief="flat", bd=0, bg=CARD, fg=MUTED, font=_font(8),
                  cursor="hand2").pack(side="right", padx=8)
        self.journal_text = _text(card, 14)
        self.journal_text.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        return view

    # ------------------------------------------------------------------ helpers
    def _button(self, parent, text: str, command, primary: bool = False) -> tk.Button:
        bg = ACCENT if primary else "#F5F5F4"
        fg = "white" if primary else TEXT
        active = ACCENT_DARK if primary else "#E7E5E4"
        button = tk.Button(parent, text=text, command=command, relief="flat", bd=0,
                           bg=bg, fg=fg, activebackground=active, activeforeground=fg,
                           font=_font(8, "bold" if primary else "normal"),
                           cursor="hand2", padx=10, pady=7, anchor="w")
        button.pack(fill="x", padx=14, pady=2)
        return button

    def _switch_row(self, parent, title: str, desc: str, getter, setter) -> None:
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x", padx=14, pady=4)
        text = tk.Frame(row, bg=CARD)
        text.pack(side="left", fill="x", expand=True)
        tk.Label(text, text=title, bg=CARD, fg=TEXT,
                 font=_font(8, "bold")).pack(anchor="w")
        tk.Label(text, text=desc, bg=CARD, fg=MUTED, font=_font(7),
                 wraplength=205, justify="left").pack(anchor="w")
        Switch(row, value=getter(), command=setter).pack(side="right", padx=(6, 0))

    def _get_science(self) -> bool:
        return self.app.science_mode

    def _set_science(self, value: bool) -> None:
        self.app.science_mode = value
        self.app._notify("Mode science activé." if value else "Mode science désactivé.")

    def _get_logtext(self) -> bool:
        return bool(self.app.settings.get("log_text"))

    def _set_logtext(self, value: bool) -> None:
        self.app.settings["log_text"] = value
        config.save_settings(self.app.settings)

    def _get_announce(self) -> bool:
        return bool(self.app.settings.get("announce_ready", True))

    def _set_announce(self, value: bool) -> None:
        self.app.settings["announce_ready"] = value
        config.save_settings(self.app.settings)

    def _set_annex(self, messages: list[tuple[str, str]]) -> None:
        for child in self.annex.winfo_children():
            child.destroy()
        if not messages:
            tk.Label(self.annex, text="Aucun message annexe pour l'instant.",
                     bg=CARD, fg=MUTED, font=_font(8)).pack(anchor="w")
            return
        for text, color in messages:
            row = tk.Frame(self.annex, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text="•", bg=CARD, fg=color, font=_font(9)).pack(side="left", padx=(0, 5))
            tk.Label(row, text=text, bg=CARD, fg=color, font=_font(8),
                     wraplength=640, justify="left", anchor="w").pack(
                side="left", fill="x", expand=True)

    # ------------------------------------------------------------------ window
    def _set_window_icon(self) -> None:
        ico = config.APP_DIR / "Assets" / "chuchoteur-numerique.ico"
        try:
            self.root.iconbitmap(default=str(ico))
        except Exception:
            pass
        try:
            image = Image.open(config.APP_DIR / "Assets" / "chuchoteur-256.png").convert("RGBA")
            self._icon_image = ImageTk.PhotoImage(image)
            self.root.iconphoto(True, self._icon_image)
            return
        except Exception:
            pass
        try:
            image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)
            draw.rounded_rectangle((2, 2, 62, 62), radius=14, fill=ACCENT)
            self._icon_image = ImageTk.PhotoImage(image)
            self.root.iconphoto(True, self._icon_image)
        except Exception:
            pass

    def _set_titlebar_color(self) -> None:
        """Barre de titre orange sur Windows 11 (ignore sur Windows 10)."""
        try:
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            dwm = ctypes.windll.dwmapi
            dwm.DwmSetWindowAttribute.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                                  ctypes.c_void_p, ctypes.c_uint]
            color = ctypes.c_int(0x000372ED)  # COLORREF 0x00BBGGRR -> #ED7203
            dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), 4)
            text = ctypes.c_int(0x00FFFFFF)
            dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text), 4)
        except Exception:
            pass

    # ------------------------------------------------------------------ events
    def _poll(self) -> None:
        try:
            while True:
                self._handle(self.app.ui_queue.get_nowait())
        except queue.Empty:
            pass
        self.root.after(150, self._poll)

    def _handle(self, event: dict) -> None:
        kind = event.get("kind")
        if kind == "lecture":
            self.time_label.configure(text=event.get("time", ""))
            _set_text(self.raw_text, event.get("raw", ""))
            _set_text(self.norm_text, event.get("normalized", ""))
            messages = [
                (f"Formule non prise en charge ({reason}) : {snippet}", RED)
                for snippet, reason in event.get("refusals", [])
            ]
            if not messages:
                messages.append(("Aucun message annexe : lecture intégrale.", GREEN))
            self._set_annex(messages)
            self.refresh_refusals()
        elif kind == "vide":
            self.time_label.configure(text=event.get("time", ""))
            _set_text(self.raw_text, "")
            _set_text(self.norm_text, "")
            self._set_annex([(event.get("message", "Aucun texte sélectionné."), MUTED)])
        elif kind == "show":
            self.show()
        elif kind == "quit":
            self.root.destroy()

    # ------------------------------------------------------------------ views
    def show_view(self, name: str) -> None:
        for frame in self.views.values():
            frame.pack_forget()
        self.views[name].pack(fill="both", expand=True)
        self._set_active_nav(name)
        if name == "refusals":
            self.refresh_refusals()
        elif name == "journal":
            self.refresh_journal()

    def _set_active_nav(self, name: str) -> None:
        for key, (row, icon, label) in self.nav_rows.items():
            active = key == name
            bg = ACCENT_SOFT if active else SIDEBAR
            row.configure(bg=bg)
            icon.configure(bg=bg, fg=ACCENT if active else MUTED)
            label.configure(bg=bg, fg=ACCENT if active else TEXT,
                            font=_font(9, "bold" if active else "normal"))

    def show(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide(self) -> None:
        self.root.withdraw()

    def run(self) -> None:
        self.root.mainloop()

    # ------------------------------------------------------------------ logs
    def _read_refusals(self, limit: int = 300) -> list[tuple[str, str, str]]:
        path = config.DATA_DIR / "logs" / "formules_refusees.log"
        if not path.exists():
            return []
        rows = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
            parts = line.split("\t")
            if len(parts) == 3:
                rows.append((parts[0], parts[1], parts[2]))
        return rows

    def refresh_refusals(self) -> None:
        rows = self._read_refusals()
        self.refusals_text.configure(state="normal")
        self.refusals_text.delete("1.0", "end")
        if not rows:
            self.refusals_text.insert("1.0", "Aucune formule refusée pour l'instant.")
        else:
            for stamp, reason, snippet in rows:
                self.refusals_text.insert("end", f"{stamp}\n")
                self.refusals_text.insert("end", f"  {reason} : {snippet}\n\n")
        self.refusals_text.configure(state="disabled")

    def refresh_journal(self) -> None:
        path = config.DATA_DIR / "logs" / "chuchoteur.log"
        content = ""
        if path.exists():
            content = "\n".join(
                path.read_text(encoding="utf-8", errors="replace").splitlines()[-400:]
            )
        self.journal_text.configure(state="normal")
        self.journal_text.delete("1.0", "end")
        self.journal_text.insert("1.0", content or "Journal vide pour l'instant.")
        self.journal_text.configure(state="disabled")
