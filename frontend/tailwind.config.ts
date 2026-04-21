import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#0071DF",
        background: "#F8F8F8",
        text: "#050C13",
        ink: "#102033",
        line: "#d8e0eb",
        sand: "#fff7eb",
        success: "#0f9f78",
        danger: "#d64545",
      },
      backgroundImage: {
        "gradient-hero": "linear-gradient(135deg, #0071DF 0%, #2A89F5 38%, #FF8A3D 100%)",
        "gradient-cta": "linear-gradient(135deg, #ff9a3c 0%, #f97316 50%, #de5d0f 100%)",
        "gradient-price": "linear-gradient(135deg, #16a34a 0%, #10b981 52%, #0f766e 100%)",
        "gradient-footer": "linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #334155 100%)",
        "mesh-surface": "radial-gradient(circle at top right, rgba(0,113,223,0.14), transparent 38%), radial-gradient(circle at bottom left, rgba(249,115,22,0.14), transparent 40%)",
      },
      borderRadius: {
        card: "14.4px",
        button: "8.4px",
      },
      boxShadow: {
        soft: "0 18px 40px rgba(15, 23, 42, 0.08)",
        lift: "0 28px 60px rgba(0, 113, 223, 0.18)",
      },
      fontFamily: {
        cairo: ["Cairo", "sans-serif"],
        sans: ["Cairo", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
