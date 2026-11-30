// Beispiele für jede Sprache – gleichzeitig ein guter Schnelltest.
import { RACER_CODE } from "./demo-racer.js";

export const EXAMPLES = [
    { id: "racer", group: "Showcase", title: "🏎️ Neon Racer (3D-Spiel)", lang: "js", code: RACER_CODE },
    {
        id: "py-hello", group: "Python", title: "Hallo & input()", lang: "python",
        code: `name = input("Wie heißt du? ")
print(f"Hallo {name}! 👋")

zahl = int(input("Gib eine Zahl ein: "))
for i in range(1, 6):
    print(f"{zahl} × {i} = {zahl * i}")
`,
    },
    {
        id: "py-plot", group: "Python", title: "numpy + matplotlib", lang: "python",
        code: `import numpy as np
import matplotlib.pyplot as plt

x = np.linspace(0, 4 * np.pi, 400)
fig, ax = plt.subplots(figsize=(7, 3.5))
ax.plot(x, np.sin(x), label="sin(x)", linewidth=2)
ax.plot(x, np.cos(x) * np.exp(-x / 8), label="gedämpfter cos", linewidth=2)
ax.fill_between(x, np.sin(x), alpha=0.15)
ax.set_title("Funktionen mit numpy")
ax.legend()
ax.grid(alpha=0.3)
plt.show()

print("Maximum von sin:", np.sin(x).max().round(3))
`,
    },
    {
        id: "py-pandas", group: "Python", title: "pandas Tabelle", lang: "python",
        code: `import pandas as pd

df = pd.DataFrame({
    "Stadt": ["Wien", "Berlin", "Zürich", "Hamburg", "Graz"],
    "Einwohner": [2_000_000, 3_700_000, 430_000, 1_900_000, 300_000],
    "Land": ["AT", "DE", "CH", "DE", "AT"],
})
print(df.sort_values("Einwohner", ascending=False).to_string(index=False))
print()
print(df.groupby("Land")["Einwohner"].sum())
`,
    },
    {
        id: "tk-calc", group: "tkinter", title: "Taschenrechner", lang: "python",
        code: `import tkinter as tk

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
`,
    },
    {
        id: "tk-todo", group: "tkinter", title: "To-do-Liste (ttk)", lang: "python",
        code: `import tkinter as tk
from tkinter import ttk, messagebox

root = tk.Tk()
root.title("To-do")
root.geometry("380x420")

frame = ttk.Frame(root, padding=12)
frame.pack(fill="both", expand=True)

ttk.Label(frame, text="Meine Aufgaben", font=("Segoe UI", 16, "bold")).pack(anchor="w")

row = ttk.Frame(frame)
row.pack(fill="x", pady=8)
entry = ttk.Entry(row)
entry.pack(side="left", fill="x", expand=True)

listbox = tk.Listbox(frame, height=10, selectmode="extended")
listbox.pack(fill="both", expand=True)

def add(event=None):
    text = entry.get().strip()
    if not text:
        messagebox.showwarning("Hinweis", "Bitte etwas eingeben.")
        return
    listbox.insert(tk.END, "• " + text)
    entry.delete(0, tk.END)
    status.set(f"{listbox.size()} Aufgaben")

def remove():
    for i in reversed(listbox.curselection()):
        listbox.delete(i)
    status.set(f"{listbox.size()} Aufgaben")

ttk.Button(row, text="Hinzufügen", command=add).pack(side="left", padx=(6, 0))
entry.bind("<Return>", add)

status = tk.StringVar(value="0 Aufgaben")
bottom = ttk.Frame(frame)
bottom.pack(fill="x", pady=(8, 0))
ttk.Label(bottom, textvariable=status).pack(side="left")
ttk.Button(bottom, text="Erledigt ✓", command=remove).pack(side="right")

for t in ["Python lernen", "Playground ausprobieren"]:
    listbox.insert(tk.END, "• " + t)
status.set(f"{listbox.size()} Aufgaben")

root.mainloop()
`,
    },
    {
        id: "tk-game", group: "tkinter", title: "Canvas-Spiel", lang: "python",
        code: `import random
import tkinter as tk

W, H = 480, 320
root = tk.Tk()
root.title("Sammle die Punkte – Pfeiltasten")
canvas = tk.Canvas(root, width=W, height=H, bg="#0f172a", highlightthickness=0)
canvas.pack()

player = canvas.create_oval(220, 140, 250, 170, fill="#38bdf8", outline="")
score = 0
score_text = canvas.create_text(10, 10, anchor="nw", text="Punkte: 0", fill="white", font=("Arial", 14, "bold"))
coin = None

def new_coin():
    global coin
    x, y = random.randint(20, W - 40), random.randint(40, H - 40)
    coin = canvas.create_oval(x, y, x + 16, y + 16, fill="#facc15", outline="")

def move(dx, dy):
    global score
    canvas.move(player, dx, dy)
    x1, y1, x2, y2 = canvas.coords(player)
    if coin in canvas.find_overlapping(x1, y1, x2, y2):
        canvas.delete(coin)
        score += 1
        canvas.itemconfig(score_text, text=f"Punkte: {score}")
        new_coin()

root.bind("<Left>", lambda e: move(-15, 0))
root.bind("<Right>", lambda e: move(15, 0))
root.bind("<Up>", lambda e: move(0, -15))
root.bind("<Down>", lambda e: move(0, 15))

def pulse(step=0):
    canvas.itemconfig(coin, fill="#facc15" if step % 2 else "#fde68a")
    root.after(300, pulse, step + 1)

new_coin()
pulse()
root.mainloop()
`,
    },
    {
        id: "turtle-spiral", group: "turtle", title: "Bunte Spirale", lang: "python",
        code: `import turtle
import colorsys

screen = turtle.Screen()
screen.bgcolor("black")
t = turtle.Turtle()
t.speed(0)
t.width(2)

for i in range(180):
    t.pencolor(colorsys.hsv_to_rgb(i / 180, 1, 1))
    t.forward(i * 1.6)
    t.left(59)

t.hideturtle()
turtle.done()
`,
    },
    {
        id: "pygame-balls", group: "pygame", title: "Hüpfende Bälle", lang: "python",
        code: `import random
import pygame

pygame.init()
screen = pygame.display.set_mode((560, 360))
pygame.display.set_caption("Bälle – Leertaste für mehr")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 28)

def make_ball():
    return {
        "pos": [random.randint(30, 530), random.randint(30, 330)],
        "vel": [random.choice([-1, 1]) * random.uniform(2, 5), random.uniform(-5, -2)],
        "r": random.randint(10, 22),
        "color": [random.randint(80, 255) for _ in range(3)],
    }

balls = [make_ball() for _ in range(8)]
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            balls.append(make_ball())

    screen.fill((15, 23, 42))
    for b in balls:
        b["vel"][1] += 0.25  # Schwerkraft
        for i, size in ((0, 560), (1, 360)):
            b["pos"][i] += b["vel"][i]
            if b["pos"][i] < b["r"] or b["pos"][i] > size - b["r"]:
                b["vel"][i] *= -0.9
                b["pos"][i] = max(b["r"], min(size - b["r"], b["pos"][i]))
        pygame.draw.circle(screen, b["color"], [int(v) for v in b["pos"]], b["r"])

    screen.blit(font.render(f"{len(balls)} Bälle · {clock.get_fps():.0f} FPS", True, (255, 255, 255)), (12, 10))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
`,
    },
    {
        id: "html-page", group: "Web", title: "HTML-Seite mit JS", lang: "html",
        code: `<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <title>Klick-Zähler</title>
  <style>
    body { font-family: system-ui, sans-serif; display: grid; place-items: center; min-height: 100vh; margin: 0;
           background: linear-gradient(135deg, #fdf2f8, #e0f2fe); }
    .card { background: white; padding: 2rem 3rem; border-radius: 16px; box-shadow: 0 10px 40px rgba(0,0,0,.08); text-align: center; }
    button { font-size: 1.1rem; padding: .7rem 1.4rem; border: 0; border-radius: 999px; background: #111; color: white; cursor: pointer; }
    button:active { transform: scale(.97); }
    #count { font-size: 4rem; font-weight: 800; margin: .5rem 0; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Klick-Zähler</h1>
    <div id="count">0</div>
    <button id="btn">Klick mich</button>
  </div>
  <script>
    let n = 0;
    document.getElementById("btn").addEventListener("click", () => {
      n++;
      document.getElementById("count").textContent = n;
      console.log("Klicks:", n);
    });
  </script>
</body>
</html>
`,
    },
    {
        id: "react-todo", group: "Web", title: "React + Tailwind + Icons", lang: "jsx",
        code: `import { useState } from "react";
import { Check, Plus, Trash2 } from "lucide-react";

export default function App() {
  const [todos, setTodos] = useState([
    { id: 1, text: "React ausprobieren", done: true },
    { id: 2, text: "Code von der KI einfügen", done: false },
  ]);
  const [text, setText] = useState("");

  const add = () => {
    if (!text.trim()) return;
    setTodos([...todos, { id: Date.now(), text, done: false }]);
    setText("");
  };

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-lg p-6">
        <h1 className="text-2xl font-bold mb-4">Aufgaben</h1>
        <div className="flex gap-2 mb-4">
          <input className="flex-1 border rounded-lg px-3 py-2" value={text}
                 onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()}
                 placeholder="Neue Aufgabe …" />
          <button onClick={add} className="bg-indigo-600 text-white rounded-lg px-3 flex items-center gap-1">
            <Plus size={18} /> Neu
          </button>
        </div>
        <ul className="space-y-2">
          {todos.map((t) => (
            <li key={t.id} className="flex items-center gap-3 p-3 rounded-lg bg-slate-50">
              <button onClick={() => setTodos(todos.map((x) => x.id === t.id ? { ...x, done: !x.done } : x))}
                      className={"w-6 h-6 rounded-full border flex items-center justify-center " + (t.done ? "bg-green-500 border-green-500 text-white" : "")}>
                {t.done && <Check size={14} />}
              </button>
              <span className={"flex-1 " + (t.done ? "line-through text-slate-400" : "")}>{t.text}</span>
              <button onClick={() => setTodos(todos.filter((x) => x.id !== t.id))} className="text-slate-400 hover:text-red-500">
                <Trash2 size={18} />
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
`,
    },
    {
        id: "ts-demo", group: "Web", title: "TypeScript", lang: "ts",
        code: `interface Produkt {
  name: string;
  preis: number;
  kategorie: "Obst" | "Gemüse";
}

const korb: Produkt[] = [
  { name: "Apfel", preis: 0.5, kategorie: "Obst" },
  { name: "Karotte", preis: 0.3, kategorie: "Gemüse" },
  { name: "Mango", preis: 1.8, kategorie: "Obst" },
];

function summe(produkte: Produkt[], kategorie?: Produkt["kategorie"]): number {
  return produkte
    .filter((p) => !kategorie || p.kategorie === kategorie)
    .reduce((s, p) => s + p.preis, 0);
}

console.log("Gesamt:", summe(korb).toFixed(2), "€");
console.log("Nur Obst:", summe(korb, "Obst").toFixed(2), "€");
console.table(korb);
`,
    },
    {
        id: "js-confetti", group: "Web", title: "JS mit npm-Paket", lang: "js",
        code: `import confetti from "canvas-confetti";

document.body.innerHTML = \`
  <div style="display:grid;place-items:center;height:100vh;font-family:system-ui">
    <button id="party" style="font-size:1.4rem;padding:1rem 2rem;border-radius:12px;border:0;background:#f59e0b;color:white;cursor:pointer">
      🎉 Konfetti!
    </button>
  </div>\`;

document.getElementById("party").onclick = () => {
  confetti({ particleCount: 150, spread: 80, origin: { y: 0.6 } });
  console.log("Party!");
};
`,
    },
    {
        id: "css-demo", group: "Web", title: "Nur CSS", lang: "css",
        code: `:root { --accent: #6366f1; }
body { background: #0f172a; color: #e2e8f0; }
h1 { background: linear-gradient(90deg, #818cf8, #f472b6); -webkit-background-clip: text; color: transparent; }
a { color: #f472b6; }
.card { background: #1e293b; border-radius: 14px; padding: 1.2rem; margin: 1rem 0; }
.btn { background: var(--accent); color: white; border: 0; padding: .6rem 1.1rem; border-radius: 8px; transition: transform .15s; }
.btn:hover { transform: translateY(-2px); }
.btn.secondary { background: transparent; border: 1px solid var(--accent); }
table { border-collapse: collapse; } td, th { border: 1px solid #334155; padding: .4rem .8rem; }
.grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; }
.item { background: #334155; padding: 1rem; border-radius: 10px; text-align: center; }
`,
    },
];
