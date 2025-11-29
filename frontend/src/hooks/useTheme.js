import { useState, useEffect, useCallback } from "react";

const THEME_CLASSES = ["theme-dark", "theme-light", "theme-sepia"];
const VALID_THEMES = ["dark", "light", "sepia"];

/**
 * Apply theme by adding the appropriate CSS class to the document root.
 * This is the recommended approach for Tailwind CSS theming.
 */
export function applyTheme(themeName) {
    const root = document.documentElement;

    // Remove all theme classes
    THEME_CLASSES.forEach((cls) => root.classList.remove(cls));

    // Add the new theme class
    const themeClass = `theme-${themeName}`;
    if (THEME_CLASSES.includes(themeClass)) {
        root.classList.add(themeClass);
    }
}

export function useTheme() {
    const [theme, setTheme] = useState(() => {
        const stored = localStorage.getItem("theme");
        if (stored && VALID_THEMES.includes(stored)) return stored;

        if (window.matchMedia("(prefers-color-scheme: light)").matches) {
            return "light";
        }
        return "dark";
    });

    const [fontSize, setFontSize] = useState(() => {
        const stored = localStorage.getItem("fontSize");
        return stored ? parseInt(stored, 10) : 100; // percentage
    });

    useEffect(() => {
        applyTheme(theme);
        localStorage.setItem("theme", theme);
    }, [theme]);

    useEffect(() => {
        document.documentElement.style.fontSize = `${fontSize}%`;
        localStorage.setItem("fontSize", fontSize.toString());
    }, [fontSize]);

    const setThemeMode = useCallback((newTheme) => {
        if (VALID_THEMES.includes(newTheme)) {
            setTheme(newTheme);
        }
    }, []);

    const increaseFontSize = useCallback(() => {
        setFontSize((prev) => Math.min(prev + 10, 150));
    }, []);

    const decreaseFontSize = useCallback(() => {
        setFontSize((prev) => Math.max(prev - 10, 70));
    }, []);

    const resetFontSize = useCallback(() => {
        setFontSize(100);
    }, []);

    return {
        theme,
        setTheme: setThemeMode,
        fontSize,
        increaseFontSize,
        decreaseFontSize,
        resetFontSize,
    };
}
