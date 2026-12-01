"""Fenetre de test : un texte selectionne, au premier plan, pour tester la capture."""
import tkinter as tk

root = tk.Tk()
root.title("Test Chuchoteur")
root.geometry("760x320+120+120")
root.attributes("-topmost", True)

txt = tk.Text(root, font=("Segoe UI", 16), wrap="word", padx=14, pady=14)
txt.pack(fill="both", expand=True)
txt.insert(
    "1.0",
    "Le petit renard traverse la forêt en silence. "
    "Il cherche un endroit chaud pour dormir, et il écoute le vent dans les branches. "
    "Demain, il ira boire au ruisseau avec ses amis.",
)
txt.tag_add("sel", "1.0", "end-1c")
txt.tag_configure("sel", background="#bcd7ff")
txt.focus_force()
root.lift()
root.after(45000, root.destroy)
root.mainloop()
