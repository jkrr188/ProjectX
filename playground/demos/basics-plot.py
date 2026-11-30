import numpy as np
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
