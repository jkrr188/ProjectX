import tkinter as tk

root = tk.Tk()
root.title("Rechner")
root.configure(bg="#1e1e2e")

display = tk.Entry(root, font=("Arial", 24), justify="right", bd=0, bg="#313244", fg="white")
display.grid(row=0, column=0, columnspan=4, sticky="nsew", padx=8, pady=8, ipady=8)

def click(key):
    if key == "C":
        display.delete(0, tk.END)
    elif key == "=":
        try:
            result = eval(display.get())
            display.delete(0, tk.END)
            display.insert(0, str(result))
        except Exception:
            display.delete(0, tk.END)
            display.insert(0, "Fehler")
    else:
        display.insert(tk.END, key)

keys = ["7", "8", "9", "/", "4", "5", "6", "*", "1", "2", "3", "-", "C", "0", "=", "+"]
for i, key in enumerate(keys):
    color = "#f38ba8" if key == "C" else "#a6e3a1" if key == "=" else "#45475a"
    tk.Button(root, text=key, width=4, font=("Arial", 18), bg=color, fg="white", bd=0,
              command=lambda k=key: click(k)).grid(row=i // 4 + 1, column=i % 4, padx=4, pady=4, sticky="nsew")

root.mainloop()
