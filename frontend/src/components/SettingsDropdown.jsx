import { useState, useRef, useEffect, useMemo } from "react";

// Format relative time (e.g., "2 minutes ago", "1 hour ago")
function formatTimeAgo(timestamp) {
    if (!timestamp) return "";

    const seconds = Math.floor((Date.now() - timestamp) / 1000);

    if (seconds < 60) return "just now";

    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;

    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;

    const days = Math.floor(hours / 24);
    if (days < 7) return `${days}d ago`;

    // For older saves, show date
    const date = new Date(timestamp);
    return date.toLocaleDateString();
}

export default function SettingsDropdown({
    theme,
    setTheme,
    fontSize,
    increaseFontSize,
    decreaseFontSize,
    resetFontSize,
    onRestart,
    onSave,
    onLoad,
    saveInfo,
}) {
    const [isOpen, setIsOpen] = useState(false);
    const [timeAgo, setTimeAgo] = useState("");
    const dropdownRef = useRef(null);

    // Update time ago display periodically
    useEffect(() => {
        if (saveInfo?.timestamp) {
            setTimeAgo(formatTimeAgo(saveInfo.timestamp));

            // Update every minute
            const interval = setInterval(() => {
                setTimeAgo(formatTimeAgo(saveInfo.timestamp));
            }, 60000);

            return () => clearInterval(interval);
        } else {
            setTimeAgo("");
        }
    }, [saveInfo?.timestamp]);

    // Close dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (
                dropdownRef.current &&
                !dropdownRef.current.contains(event.target)
            ) {
                setIsOpen(false);
            }
        };
        document.addEventListener("mousedown", handleClickOutside);
        return () =>
            document.removeEventListener("mousedown", handleClickOutside);
    }, []);

    // Close on escape
    useEffect(() => {
        const handleEscape = (e) => {
            if (e.key === "Escape") setIsOpen(false);
        };
        window.addEventListener("keydown", handleEscape);
        return () => window.removeEventListener("keydown", handleEscape);
    }, []);

    const themeOptions = [
        { value: "dark", label: "Dark", icon: "🌙" },
        { value: "light", label: "Light", icon: "☀️" },
        { value: "sepia", label: "Sepia", icon: "📜" },
    ];

    return (
        <div className="relative" ref={dropdownRef}>
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="p-2 rounded-lg bg-surface0 hover:bg-surface1 transition-colors"
                title="Settings">
                <svg
                    className="w-5 h-5 text-text"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24">
                    <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
                    />
                    <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
                    />
                </svg>
            </button>

            {isOpen && (
                <div className="absolute right-0 mt-2 w-64 bg-mantle border border-surface0 rounded-lg shadow-xl z-50 animate-fade-in">
                    {/* Theme Section */}
                    <div className="p-4 border-b border-surface0">
                        <h3 className="text-sm font-semibold text-text mb-3">
                            Theme
                        </h3>
                        <div className="flex gap-2">
                            {themeOptions.map((option) => (
                                <button
                                    key={option.value}
                                    onClick={() => setTheme(option.value)}
                                    className={`flex-1 py-2 px-3 rounded-lg text-sm font-medium transition-colors ${
                                        theme === option.value
                                            ? "bg-blue text-base"
                                            : "bg-surface0 text-text hover:bg-surface1"
                                    }`}>
                                    <span className="block text-center">
                                        {option.icon}
                                    </span>
                                    <span className="block text-center text-xs mt-1">
                                        {option.label}
                                    </span>
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Font Size Section */}
                    <div className="p-4 border-b border-surface0">
                        <h3 className="text-sm font-semibold text-text mb-3">
                            Font Size
                        </h3>
                        <div className="flex items-center justify-between">
                            <button
                                onClick={decreaseFontSize}
                                className="w-10 h-10 rounded-lg bg-surface0 hover:bg-surface1 text-text font-bold transition-colors"
                                title="Decrease font size">
                                A-
                            </button>
                            <button
                                onClick={resetFontSize}
                                className="px-3 py-2 rounded-lg bg-surface0 hover:bg-surface1 text-text text-sm transition-colors"
                                title="Reset font size">
                                {fontSize}%
                            </button>
                            <button
                                onClick={increaseFontSize}
                                className="w-10 h-10 rounded-lg bg-surface0 hover:bg-surface1 text-text font-bold transition-colors"
                                title="Increase font size">
                                A+
                            </button>
                        </div>
                        <div className="mt-2 h-1 bg-surface0 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-blue transition-all duration-200"
                                style={{
                                    width: `${((fontSize - 70) / 80) * 100}%`,
                                }}
                            />
                        </div>
                    </div>

                    {/* Save/Load Section */}
                    <div className="p-4 border-b border-surface0">
                        <div className="flex items-center justify-between mb-3">
                            <h3 className="text-sm font-semibold text-text">
                                Game
                            </h3>
                            {saveInfo && timeAgo && (
                                <span className="text-xs text-overlay0">
                                    Saved {timeAgo}
                                </span>
                            )}
                        </div>
                        <div className="flex gap-2">
                            <button
                                onClick={() => {
                                    setIsOpen(false);
                                    onSave?.();
                                }}
                                className="flex-1 py-2 px-3 rounded-lg bg-green/20 hover:bg-green/30 text-green font-medium transition-colors flex items-center justify-center gap-2"
                                title="Save game">
                                <svg
                                    className="w-4 h-4"
                                    fill="none"
                                    stroke="currentColor"
                                    viewBox="0 0 24 24">
                                    <path
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        strokeWidth={2}
                                        d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"
                                    />
                                </svg>
                                Save
                            </button>
                            <button
                                onClick={() => {
                                    setIsOpen(false);
                                    onLoad?.();
                                }}
                                disabled={!saveInfo}
                                className={`flex-1 py-2 px-3 rounded-lg font-medium transition-colors flex items-center justify-center gap-2 ${
                                    saveInfo
                                        ? "bg-blue/20 hover:bg-blue/30 text-blue"
                                        : "bg-surface0 text-overlay0 cursor-not-allowed"
                                }`}
                                title={
                                    saveInfo
                                        ? `Load save from ${timeAgo}`
                                        : "No saved game"
                                }>
                                <svg
                                    className="w-4 h-4"
                                    fill="none"
                                    stroke="currentColor"
                                    viewBox="0 0 24 24">
                                    <path
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        strokeWidth={2}
                                        d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"
                                    />
                                </svg>
                                Load
                            </button>
                        </div>
                    </div>

                    {/* Actions Section */}
                    <div className="p-4">
                        <button
                            onClick={() => {
                                setIsOpen(false);
                                onRestart();
                            }}
                            className="w-full py-2 px-4 rounded-lg bg-red/20 hover:bg-red/30 text-red font-medium transition-colors flex items-center justify-center gap-2">
                            <svg
                                className="w-4 h-4"
                                fill="none"
                                stroke="currentColor"
                                viewBox="0 0 24 24">
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                                />
                            </svg>
                            Restart Game
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
