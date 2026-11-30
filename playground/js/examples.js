// Demos und Beispiele. Der Code liegt in playground/demos/ und wird bei Bedarf geladen.

export const EXAMPLES = [
    { id: "racer", group: "🎮 Spiele", title: "Neon Racer – 3D-Rennspiel", lang: "js", file: "racer.js" },
    { id: "shooter", group: "🎮 Spiele", title: "Space Shooter (Python)", lang: "python", file: "shooter.py" },
    { id: "galaxy", group: "✨ Effekte", title: "Galaxie aus 100.000 Sternen", lang: "js", file: "galaxy.js" },
    { id: "shader", group: "✨ Effekte", title: "Shader-Kunst: flüssiges Metall", lang: "js", file: "shader.js" },
    { id: "mandelbrot", group: "✨ Effekte", title: "Mandelbrot-Zoom (Python)", lang: "python", file: "mandelbrot.py" },
    { id: "boids", group: "🧪 Simulation", title: "Vogelschwarm (Python)", lang: "python", file: "boids.py" },
    { id: "synth", group: "🎵 Musik", title: "Synthesizer mit Visualizer", lang: "js", file: "synth.js" },
    { id: "basics-input", group: "📚 Basics", title: "Python: input() & print()", lang: "python", file: "basics-input.py" },
    { id: "basics-plot", group: "📚 Basics", title: "Python: numpy + matplotlib", lang: "python", file: "basics-plot.py" },
    { id: "basics-tkinter", group: "📚 Basics", title: "Python: tkinter-Rechner", lang: "python", file: "basics-tkinter.py" },
];

const cache = new Map();

/** Lädt den Code eines Beispiels (mit Cache). */
export async function loadExample(ex) {
    if (!cache.has(ex.id)) {
        cache.set(ex.id, fetch(new URL(`../demos/${ex.file}`, import.meta.url)).then((res) => {
            if (!res.ok) throw new Error(`Beispiel ${ex.file} konnte nicht geladen werden (${res.status})`);
            return res.text();
        }));
    }
    try {
        return await cache.get(ex.id);
    } catch (e) {
        cache.delete(ex.id);
        throw e;
    }
}
