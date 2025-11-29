import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./index.css";
import { applyTheme } from "./hooks/useTheme.js";

// Apply theme immediately before React mounts to prevent flash of wrong theme
function applyInitialTheme() {
    const stored = localStorage.getItem("theme");
    let themeName = "dark";
    if (stored && ["dark", "light", "sepia"].includes(stored)) {
        themeName = stored;
    } else if (window.matchMedia("(prefers-color-scheme: light)").matches) {
        themeName = "light";
    }
    applyTheme(themeName);
}

applyInitialTheme();

ReactDOM.createRoot(document.getElementById("root")).render(
    <React.StrictMode>
        <App />
    </React.StrictMode>
);
