import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#080C16",
        sidebar: "#0B1120",
        card: "#111827",
        elevated: "#172033",
        border: "#263244",
        "border-strong": "#36465E",
        primary: "#8B5CF6",
        indigo: "#6366F1",
        cyan: "#22D3EE",
        ok: "#22C55E",
        warn: "#F59E0B",
        bad: "#EF4444",
        txt: "#F8FAFC",
        muted: "#94A3B8",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(0, 0, 0, 0.35), 0 8px 24px -12px rgba(0, 0, 0, 0.55)",
        glow: "0 0 0 1px rgba(139, 92, 246, 0.35), 0 8px 28px -8px rgba(139, 92, 246, 0.35)",
      },
      keyframes: {
        pulseDot: {
          "0%, 100%": { opacity: "0.45", transform: "scale(0.95)" },
          "50%": { opacity: "1", transform: "scale(1.08)" },
        },
        fadeUp: {
          from: { opacity: "0", transform: "translateY(10px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        pulseDot: "pulseDot 2s ease-in-out infinite",
        fadeUp: "fadeUp 0.5s ease-out both",
      },
    },
  },
  plugins: [],
} satisfies Config;
