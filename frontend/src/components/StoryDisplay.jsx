import { useMemo } from "react";

function parseText(text) {
    // Parse markdown-style formatting
    // Handle **bold** and *italic*
    const parts = [];
    let remaining = text;

    while (remaining.length > 0) {
        // Check for bold
        const boldMatch = remaining.match(/\*\*([^*]+)\*\*/);
        // Check for italic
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
            // Add text before the match
            if (nextMatch.index > 0) {
                parts.push({
                    type: "text",
                    content: remaining.substring(0, nextMatch.index),
                });
            }
            // Add the formatted text
            parts.push({ type: matchType, content: nextMatch[1] });
            // Continue with remaining text
            remaining = remaining.substring(
                nextMatch.index + nextMatch[0].length
            );
        } else {
            // No more matches, add remaining text
            parts.push({ type: "text", content: remaining });
            break;
        }
    }

    return parts;
}

function TextSegment({ segment }) {
    const parts = useMemo(() => parseText(segment.content), [segment.content]);

    return (
        <p className="story-text mb-4 animate-fade-in">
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
}

function ErrorSegment({ segment }) {
    return (
        <div className="bg-red/10 border border-red/30 text-red px-4 py-3 rounded-lg mb-4 animate-fade-in">
            {segment.content}
        </div>
    );
}

function StatChartSegment({ segment }) {
    const renderStatItem = (item, index) => {
        const value = item.value;
        const label = item.label || item.variable;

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
                                    {label}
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
                        <span className="text-subtext0">{label}:</span>
                        <span className="text-text font-medium">
                            {String(value)}
                        </span>
                    </div>
                );

            case "opposed_pair":
                const oppPct = Math.min(100, Math.max(0, Number(value) || 50));
                return (
                    <div key={index}>
                        <div className="relative h-7 rounded-full overflow-hidden flex">
                            {/* Left side (teal) - shows when value is low */}
                            <div
                                className="h-full bg-teal transition-all duration-300"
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
                                    {label}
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
                        <span className="text-subtext0">{label}:</span>
                        <span className="text-text">{String(value)}</span>
                    </div>
                );
        }
    };

    return (
        <div className="bg-surface0/30 border border-surface1 rounded-lg p-4 mb-4 animate-fade-in">
            <div className="space-y-2">
                {segment.items.map((item, index) =>
                    renderStatItem(item, index)
                )}
            </div>
        </div>
    );
}

function SystemSegment({ segment }) {
    return (
        <div className="bg-green/10 border border-green/30 text-green px-4 py-3 rounded-lg mb-4 animate-fade-in text-center font-medium">
            {segment.content}
        </div>
    );
}

function ImageSegment({ segment }) {
    const alignmentClasses = {
        left: "mr-auto",
        center: "mx-auto",
        right: "ml-auto",
    };

    return (
        <div
            className={`mb-4 animate-fade-in flex ${
                alignmentClasses[segment.alignment] || alignmentClasses.center
            }`}>
            <img
                src={segment.src}
                alt=""
                className="max-w-full h-auto rounded-lg shadow-lg"
                style={{ maxHeight: "400px" }}
            />
        </div>
    );
}

export default function StoryDisplay({ segments }) {
    if (segments.length === 0) {
        return null;
    }

    return (
        <div className="prose prose-invert max-w-none">
            {segments.map((segment, index) => {
                if (segment.type === "text") {
                    return <TextSegment key={index} segment={segment} />;
                } else if (segment.type === "error") {
                    return <ErrorSegment key={index} segment={segment} />;
                } else if (segment.type === "stat_chart") {
                    return <StatChartSegment key={index} segment={segment} />;
                } else if (segment.type === "system") {
                    return <SystemSegment key={index} segment={segment} />;
                } else if (segment.type === "image") {
                    return <ImageSegment key={index} segment={segment} />;
                }
                return null;
            })}
        </div>
    );
}
