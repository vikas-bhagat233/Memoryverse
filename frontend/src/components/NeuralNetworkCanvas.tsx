import { useEffect, useRef } from "react";

/** Decorative animation: agents (cyan) exchanging signals with a central memory node (purple). Not data. */
export default function NeuralNetworkCanvas({ className = "" }: { className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const g = c.getContext("2d");
    if (!g) return;

    let raf = 0;
    let t = 0;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const N = 7;

    const renderFrame = () => {
      const dpr = window.devicePixelRatio || 1;
      const W = c.width;
      const H = c.height;
      if (!W || !H) return;
      const cx = W / 2;
      const cy = H / 2;
      const R = Math.min(W, H) * 0.36;

      g.clearRect(0, 0, W, H);

      for (let i = 0; i < N; i++) {
        const a = (i / N) * Math.PI * 2 + t * 0.0004;
        const x = cx + Math.cos(a) * R;
        const y = cy + Math.sin(a) * R * 0.85;
        const nx = cx + Math.cos(a + (2 * Math.PI) / N) * R;
        const ny = cy + Math.sin(a + (2 * Math.PI) / N) * R * 0.85;

        g.strokeStyle = "rgba(99, 102, 241, 0.32)";
        g.lineWidth = 1.25 * dpr;
        g.beginPath();
        g.moveTo(x, y);
        g.lineTo(cx, cy);
        g.moveTo(x, y);
        g.lineTo(nx, ny);
        g.stroke();

        const p = (t * 0.0006 + i / N) % 1;
        const px = x + (cx - x) * p;
        const py = y + (cy - y) * p;
        g.fillStyle = "#22D3EE";
        g.beginPath();
        g.arc(px, py, 3.2 * dpr, 0, Math.PI * 2);
        g.fill();

        g.fillStyle = "#818CF8";
        g.beginPath();
        g.arc(x, y, 7 * dpr, 0, Math.PI * 2);
        g.fill();

        g.strokeStyle = "rgba(34, 211, 238, 0.5)";
        g.lineWidth = 1.5 * dpr;
        g.beginPath();
        g.arc(x, y, 10 * dpr, 0, Math.PI * 2);
        g.stroke();
      }

      const pulse = 1 + Math.sin(t * 0.003) * 0.08;
      const grad = g.createRadialGradient(cx, cy, 0, cx, cy, 46 * dpr * pulse);
      grad.addColorStop(0, "rgba(139, 92, 246, 0.95)");
      grad.addColorStop(0.5, "rgba(139, 92, 246, 0.3)");
      grad.addColorStop(1, "rgba(139, 92, 246, 0)");
      g.fillStyle = grad;
      g.beginPath();
      g.arc(cx, cy, 46 * dpr * pulse, 0, Math.PI * 2);
      g.fill();

      g.fillStyle = "#8B5CF6";
      g.beginPath();
      g.arc(cx, cy, 15 * dpr, 0, Math.PI * 2);
      g.fill();
    };

    const resize = () => {
      const dpr = window.devicePixelRatio || 1;
      c.width = Math.max(1, Math.floor(c.clientWidth * dpr));
      c.height = Math.max(1, Math.floor(c.clientHeight * dpr));
      renderFrame();
    };

    const loop = () => {
      renderFrame();
      t += 16;
      if (!reduce) raf = requestAnimationFrame(loop);
    };

    resize();
    window.addEventListener("resize", resize);
    if (!reduce) raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return <canvas ref={ref} className={className} role="img" aria-label="Animated network of agents connected to a shared memory node" />;
}
