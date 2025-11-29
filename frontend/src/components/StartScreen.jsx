import { useTheme } from "../hooks/useTheme";

// Format timestamp to "X ago" format
function formatTimeAgo(timestamp) {
    const now = Date.now();
    const diff = now - timestamp;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (days > 0) return `${days} day${days > 1 ? "s" : ""} ago`;
    if (hours > 0) return `${hours} hour${hours > 1 ? "s" : ""} ago`;
    if (minutes > 0) return `${minutes} minute${minutes > 1 ? "s" : ""} ago`;
    return "just now";
}

export default function StartScreen({
    onStart,
    savedGames = [],
    onContinue,
    metadata,
}) {
    const { theme, setTheme } = useTheme();

    // Extract metadata with fallbacks
    const title = metadata?.title || "ChoiceScript Interpreter";
    const subtitle = metadata?.shortDescription || "Interactive Fiction Engine";
    const description =
        metadata?.description ||
        "Experience interactive stories where your choices shape the narrative. Every decision matters, every path leads somewhere new.";

    const cycleTheme = () => {
        const themes = ["dark", "light", "sepia"];
        const currentIndex = themes.indexOf(theme);
        const nextIndex = (currentIndex + 1) % themes.length;
        setTheme(themes[nextIndex]);
    };

    const getThemeIcon = () => {
        switch (theme) {
            case "dark":
                return (
                    <svg
                        className="w-5 h-5 text-mauve"
                        fill="currentColor"
                        viewBox="0 0 20 20">
                        <path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z" />
                    </svg>
                );
            case "light":
                return (
                    <svg
                        className="w-5 h-5 text-yellow"
                        fill="currentColor"
                        viewBox="0 0 20 20">
                        <path
                            fillRule="evenodd"
                            d="M10 2a1 1 0 011 1v1a1 1 0 11-2 0V3a1 1 0 011-1zm4 8a4 4 0 11-8 0 4 4 0 018 0zm-.464 4.95l.707.707a1 1 0 001.414-1.414l-.707-.707a1 1 0 00-1.414 1.414zm2.12-10.607a1 1 0 010 1.414l-.706.707a1 1 0 11-1.414-1.414l.707-.707a1 1 0 011.414 0zM17 11a1 1 0 100-2h-1a1 1 0 100 2h1zm-7 4a1 1 0 011 1v1a1 1 0 11-2 0v-1a1 1 0 011-1zM5.05 6.464A1 1 0 106.465 5.05l-.708-.707a1 1 0 00-1.414 1.414l.707.707zm1.414 8.486l-.707.707a1 1 0 01-1.414-1.414l.707-.707a1 1 0 011.414 1.414zM4 11a1 1 0 100-2H3a1 1 0 000 2h1z"
                            clipRule="evenodd"
                        />
                    </svg>
                );
            case "sepia":
                return (
                    <svg
                        className="w-5 h-5 text-peach"
                        fill="currentColor"
                        viewBox="0 0 24 24">
                        <path d="M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm-2 16H7c-.55 0-1-.45-1-1V6c0-.55.45-1 1-1h10c.55 0 1 .45 1 1v12c0 .55-.45 1-1 1z" />
                        <path d="M8 7h8v2H8zM8 11h8v2H8zM8 15h5v2H8z" />
                    </svg>
                );
            default:
                return null;
        }
    };

    return (
        <div className="flex-1 flex items-center justify-center p-8 relative">
            {/* Theme toggle in corner */}
            <button
                onClick={cycleTheme}
                className="absolute top-4 right-4 p-2 rounded-lg bg-surface0 hover:bg-surface1 transition-colors"
                title={`Current: ${theme}. Click to change theme`}>
                {getThemeIcon()}
            </button>

            <div className="text-center max-w-lg animate-fade-in">
                <div className="mb-8">
                    <h1 className="text-5xl font-serif font-bold text-pink mb-4">
                        {title}
                    </h1>
                    <p className="text-xl text-subtext0">{subtitle}</p>
                </div>

                <div className="mb-12">
                    <div className="w-24 h-1 bg-gradient-to-r from-blue via-mauve to-pink mx-auto rounded-full" />
                </div>

                <p className="text-text mb-8 leading-relaxed">{description}</p>

                <div className="flex flex-col gap-4 items-center">
                    {/* Show Continue button if there are saved games */}
                    {savedGames.length > 0 &&
                        savedGames.map((save) => (
                            <button
                                key={save.key}
                                onClick={() => onContinue(save)}
                                className="btn-primary text-lg px-8 py-4 inline-flex items-center gap-3">
                                <svg
                                    className="w-5 h-5 flex-shrink-0"
                                    fill="currentColor"
                                    viewBox="0 0 20 20">
                                    <path
                                        fillRule="evenodd"
                                        d="M7.707 3.293a1 1 0 010 1.414L5.414 7H11a7 7 0 017 7v2a1 1 0 11-2 0v-2a5 5 0 00-5-5H5.414l2.293 2.293a1 1 0 11-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z"
                                        clipRule="evenodd"
                                    />
                                </svg>
                                <span className="flex flex-col items-start">
                                    <span>Continue: {save.title}</span>
                                    <span className="text-xs opacity-75">
                                        {formatTimeAgo(save.timestamp)}
                                    </span>
                                </span>
                            </button>
                        ))}

                    <button
                        onClick={onStart}
                        className={`text-lg px-10 py-4 inline-flex items-center gap-3 ${
                            savedGames.length > 0
                                ? "btn-secondary"
                                : "btn-primary"
                        }`}>
                        <svg
                            className="w-5 h-5"
                            fill="currentColor"
                            viewBox="0 0 20 20">
                            <path d="M6.3 2.841A1.5 1.5 0 004 4.11V15.89a1.5 1.5 0 002.3 1.269l9.344-5.89a1.5 1.5 0 000-2.538L6.3 2.84z" />
                        </svg>
                        {savedGames.length > 0
                            ? "New Game"
                            : "Begin Your Story"}
                    </button>
                </div>

                <p className="text-overlay0 text-sm mt-8">
                    Make sure the Python server is running on port 8765
                </p>
            </div>
        </div>
    );
}
