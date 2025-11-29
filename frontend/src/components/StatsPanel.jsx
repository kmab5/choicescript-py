import { useEffect } from "react";

export default function StatsPanel({
    segments,
    prompt,
    stats,
    onClose,
    onNavigate,
}) {
    // Close on escape key
    useEffect(() => {
        const handleEscape = (e) => {
            if (e.key === "Escape") {
                onClose();
            }
        };
        window.addEventListener("keydown", handleEscape);
        return () => window.removeEventListener("keydown", handleEscape);
    }, [onClose]);

    const getStatValue = (variable) => {
        if (stats && variable in stats) {
            return stats[variable];
        }
        return null;
    };

    const renderStatChart = (items) => {
        return (
            <div className="bg-surface0/30 border border-surface1 rounded-lg p-4 mb-4">
                <div className="space-y-2">
                    {items.map((item, index) => renderStatItem(item, index))}
                </div>
            </div>
        );
    };

    const renderStatItem = (item, index) => {
        const value =
            item.value !== undefined ? item.value : getStatValue(item.variable);

        if (value === null || value === undefined) {
            return null;
        }

        switch (item.type) {
            case "percent":
                const pct = Math.min(100, Math.max(0, Number(value) || 0));
                return (
                    <div key={index}>
                        <div className="relative h-7 bg-surface0 rounded-full overflow-hidden">
                            <div
                                className="absolute inset-y-0 left-0 bg-blue rounded-full transition-all duration-300"
                                style={{ width: `${pct}%` }}
                            />
                            <div className="absolute inset-0 flex items-center justify-between px-3 text-sm">
                                <span className="text-text font-medium">
                                    {item.label}
                                </span>
                                <span className="text-text font-bold">
                                    {Math.round(pct)}%
                                </span>
                            </div>
                        </div>
                    </div>
                );

            case "text":
                return (
                    <div key={index} className="mb-2 flex justify-between">
                        <span className="text-subtext0">{item.label}:</span>
                        <span className="text-text font-medium">
                            {String(value)}
                        </span>
                    </div>
                );

            case "opposed_pair":
                // For opposed pairs, show two sides fighting against each other
                // 0% = full left, 100% = full right, 50% = balanced
                const oppPct = Math.min(100, Math.max(0, Number(value) || 50));
                return (
                    <div key={index}>
                        <div className="relative h-7 rounded-full overflow-hidden flex">
                            {/* Left side (teal) - shows when value is low */}
                            <div
                                className="h-full bg-blue transition-all duration-300"
                                style={{ width: `${100 - oppPct}%` }}
                            />
                            {/* Right side (maroon) - shows when value is high */}
                            <div
                                className="h-full bg-maroon transition-all duration-300"
                                style={{ width: `${oppPct}%` }}
                            />
                            {/* Labels overlay */}
                            <div className="absolute inset-0 flex items-center justify-between px-3 text-sm">
                                <span className="text-text font-bold">
                                    {item.label}
                                </span>
                                <span className="text-text font-bold">
                                    {item.opposedLabel || ""}
                                </span>
                            </div>
                        </div>
                    </div>
                );

            default:
                return (
                    <div key={index} className="mb-2 flex justify-between">
                        <span className="text-subtext0">{item.label}:</span>
                        <span className="text-text">{String(value)}</span>
                    </div>
                );
        }
    };

    // Parse text for bold/italic formatting (same as StoryDisplay)
    const parseFormattedText = (text) => {
        const parts = [];
        let remaining = text;
        // First convert HTML tags to markdown-style
        remaining = remaining.replace(/<b>/g, "**").replace(/<\/b>/g, "**");
        remaining = remaining.replace(/<i>/g, "*").replace(/<\/i>/g, "*");

        while (remaining.length > 0) {
            const boldMatch = remaining.match(/\*\*([^*]+)\*\*/);
            const italicMatch = remaining.match(/(?<!\*)\*([^*]+)\*(?!\*)/);

            let nextMatch = null;
            let matchType = null;

            if (
                boldMatch &&
                (!italicMatch || boldMatch.index <= italicMatch.index)
            ) {
                nextMatch = boldMatch;
                matchType = "bold";
            } else if (italicMatch) {
                nextMatch = italicMatch;
                matchType = "italic";
            }

            if (nextMatch) {
                if (nextMatch.index > 0) {
                    parts.push({
                        type: "text",
                        content: remaining.substring(0, nextMatch.index),
                    });
                }
                parts.push({ type: matchType, content: nextMatch[1] });
                remaining = remaining.substring(
                    nextMatch.index + nextMatch[0].length
                );
            } else {
                parts.push({ type: "text", content: remaining });
                break;
            }
        }
        return parts;
    };

    const renderSegment = (segment, index) => {
        if (segment.type === "text") {
            const parts = parseFormattedText(segment.content);
            return (
                <p key={index} className="text-text mb-3 text-lg">
                    {parts.map((part, i) => {
                        if (part.type === "bold") {
                            return <strong key={i}>{part.content}</strong>;
                        } else if (part.type === "italic") {
                            return <em key={i}>{part.content}</em>;
                        }
                        return <span key={i}>{part.content}</span>;
                    })}
                </p>
            );
        } else if (segment.type === "stat_chart") {
            return <div key={index}>{renderStatChart(segment.items)}</div>;
        } else if (segment.type === "error") {
            return (
                <div
                    key={index}
                    className="bg-red/10 border border-red/30 text-red px-4 py-3 rounded-lg mb-4">
                    {segment.content}
                </div>
            );
        }
        return null;
    };

    const handleChoiceClick = (index, option) => {
        // Extract the label from the choice text if it contains a goto
        // The choices in stats screen navigate to labels
        const choiceText = option.text.toLowerCase();
        // Map common choice texts to labels
        if (choiceText.includes("player")) {
            onNavigate("player");
        } else if (choiceText.includes("rhythm")) {
            onNavigate("rhythms");
        } else if (choiceText.includes("relationship")) {
            onNavigate("relationships");
        }
    };

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            {/* Backdrop */}
            <div
                className="absolute inset-0 bg-crust/80 backdrop-blur-sm"
                onClick={onClose}
            />

            {/* Panel */}
            <div className="relative bg-mantle border border-surface0 rounded-xl shadow-2xl w-full max-w-lg max-h-[80vh] overflow-hidden animate-fade-in">
                {/* Header */}
                <div className="flex items-center justify-between px-6 py-4 border-b border-surface0">
                    <h2 className="text-xl font-serif font-bold text-pink">
                        Stats
                    </h2>
                    <button
                        onClick={onClose}
                        className="text-subtext0 hover:text-text transition-colors p-1"
                        aria-label="Close">
                        <svg
                            xmlns="http://www.w3.org/2000/svg"
                            className="h-6 w-6"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor">
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M6 18L18 6M6 6l12 12"
                            />
                        </svg>
                    </button>
                </div>

                {/* Content */}
                <div className="px-6 py-4 overflow-y-auto max-h-[calc(80vh-8rem)]">
                    {segments && segments.length > 0 ? (
                        segments.map((segment, index) =>
                            renderSegment(segment, index)
                        )
                    ) : (
                        <p className="text-subtext0 text-center py-8">
                            Loading stats...
                        </p>
                    )}
                </div>

                {/* Navigation / Choices */}
                {prompt && prompt.type === "choice" && (
                    <div className="px-6 py-4 border-t border-surface0 bg-base/50">
                        <div className="flex flex-wrap gap-2">
                            {prompt.options.map((option, index) => (
                                <button
                                    key={index}
                                    onClick={() =>
                                        handleChoiceClick(index, option)
                                    }
                                    className="px-4 py-2 bg-surface0 hover:bg-surface1 text-text rounded-lg transition-colors text-sm">
                                    {option.text}
                                </button>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
