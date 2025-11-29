import { useEffect, useRef } from "react";

export default function AchievementsPanel({
    achievements,
    totalPoints,
    earnedPoints,
    onClose,
}) {
    const panelRef = useRef(null);

    // Close on escape key
    useEffect(() => {
        const handleKeyDown = (e) => {
            if (e.key === "Escape") {
                onClose();
            }
        };
        document.addEventListener("keydown", handleKeyDown);
        return () => document.removeEventListener("keydown", handleKeyDown);
    }, [onClose]);

    // Close on click outside
    const handleBackdropClick = (e) => {
        if (panelRef.current && !panelRef.current.contains(e.target)) {
            onClose();
        }
    };

    // Separate earned and unearned achievements
    const earnedAchievements = achievements.filter((a) => a.earned);
    const unearnedAchievements = achievements.filter(
        (a) => !a.earned && a.visible
    );
    const hiddenCount = achievements.filter(
        (a) => !a.earned && !a.visible
    ).length;

    return (
        <div
            className="fixed inset-0 bg-crust/80 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            onClick={handleBackdropClick}>
            <div
                ref={panelRef}
                className="bg-surface0 rounded-xl shadow-xl max-w-2xl w-full max-h-[80vh] overflow-hidden flex flex-col">
                {/* Header */}
                <div className="bg-mantle px-6 py-4 flex items-center justify-between border-b border-surface1">
                    <div>
                        <h2 className="text-xl font-serif font-bold text-pink">
                            Achievements
                        </h2>
                        <p className="text-sm text-subtext0">
                            {earnedPoints} / {totalPoints} points
                        </p>
                    </div>
                    <button
                        onClick={onClose}
                        className="text-overlay0 hover:text-text transition-colors p-2"
                        aria-label="Close">
                        <svg
                            className="w-6 h-6"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24">
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M6 18L18 6M6 6l12 12"
                            />
                        </svg>
                    </button>
                </div>

                {/* Progress Bar */}
                <div className="px-6 py-3 bg-mantle border-b border-surface1">
                    <div className="flex items-center gap-4">
                        <div className="flex-1 bg-surface1 rounded-full h-3 overflow-hidden">
                            <div
                                className="bg-green h-full rounded-full transition-all duration-500"
                                style={{
                                    width:
                                        totalPoints > 0
                                            ? `${
                                                  (earnedPoints / totalPoints) *
                                                  100
                                              }%`
                                            : "0%",
                                }}
                            />
                        </div>
                        <span className="text-sm text-subtext0 whitespace-nowrap">
                            {earnedAchievements.length} / {achievements.length}{" "}
                            unlocked
                        </span>
                    </div>
                </div>

                {/* Achievement List */}
                <div className="flex-1 overflow-y-auto p-6 space-y-4">
                    {achievements.length === 0 ? (
                        <p className="text-center text-subtext0 py-8">
                            No achievements available for this game.
                        </p>
                    ) : (
                        <>
                            {/* Earned Achievements */}
                            {earnedAchievements.length > 0 && (
                                <div className="space-y-3">
                                    <h3 className="text-sm font-semibold text-green uppercase tracking-wide">
                                        Unlocked
                                    </h3>
                                    {earnedAchievements.map((achievement) => (
                                        <AchievementCard
                                            key={achievement.codename}
                                            achievement={achievement}
                                            earned={true}
                                        />
                                    ))}
                                </div>
                            )}

                            {/* Unearned Visible Achievements */}
                            {unearnedAchievements.length > 0 && (
                                <div className="space-y-3">
                                    <h3 className="text-sm font-semibold text-overlay0 uppercase tracking-wide">
                                        Locked
                                    </h3>
                                    {unearnedAchievements.map((achievement) => (
                                        <AchievementCard
                                            key={achievement.codename}
                                            achievement={achievement}
                                            earned={false}
                                        />
                                    ))}
                                </div>
                            )}

                            {/* Hidden achievements count */}
                            {hiddenCount > 0 && (
                                <div className="text-center text-subtext0 text-sm py-4 border-t border-surface1">
                                    <span className="inline-flex items-center gap-2">
                                        <svg
                                            className="w-4 h-4"
                                            fill="none"
                                            stroke="currentColor"
                                            viewBox="0 0 24 24">
                                            <path
                                                strokeLinecap="round"
                                                strokeLinejoin="round"
                                                strokeWidth={2}
                                                d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                                            />
                                        </svg>
                                        {hiddenCount} hidden achievement
                                        {hiddenCount > 1 ? "s" : ""}
                                    </span>
                                </div>
                            )}
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}

function AchievementCard({ achievement, earned }) {
    return (
        <div
            className={`rounded-lg p-4 flex gap-4 ${
                earned
                    ? "bg-green/10 border border-green/30"
                    : "bg-surface1 border border-surface2"
            }`}>
            {/* Trophy Icon */}
            <div
                className={`flex-shrink-0 w-12 h-12 rounded-lg flex items-center justify-center ${
                    earned ? "bg-green/20" : "bg-overlay0/20"
                }`}>
                <svg
                    className={`w-7 h-7 ${
                        earned ? "text-green" : "text-overlay0"
                    }`}
                    fill="currentColor"
                    viewBox="0 0 24 24">
                    <path d="M12 15c-3.87 0-7 3.13-7 7h14c0-3.87-3.13-7-7-7zm-1-1h2V9h-2v5zm-2.33-4.1c-.17.21-.1.52.15.64l.63.31c.26.13.56.01.69-.24.15-.28.31-.54.49-.77.34-.44.56-.99.56-1.59 0-1.24-1.01-2.25-2.25-2.25S6.69 8.01 6.69 9.25c0 .6.22 1.15.56 1.59.18.23.34.49.49.77.13.25.43.37.69.24l.63-.31c.25-.12.32-.43.15-.64-.22-.28-.41-.56-.56-.91-.15-.33-.22-.68-.22-1.04 0-.53.43-.97.97-.97s.97.44.97.97c0 .36-.07.71-.22 1.04-.15.35-.34.63-.56.91zM12 1C8.69 1 6 3.69 6 7h2c0-2.21 1.79-4 4-4s4 1.79 4 4h2c0-3.31-2.69-6-6-6z" />
                </svg>
            </div>

            {/* Content */}
            <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2">
                    <h4
                        className={`font-semibold ${
                            earned ? "text-green" : "text-text"
                        }`}>
                        {achievement.title}
                    </h4>
                    <span
                        className={`text-sm px-2 py-0.5 rounded ${
                            earned
                                ? "bg-green/20 text-green"
                                : "bg-overlay0/20 text-overlay0"
                        }`}>
                        {achievement.points} pts
                    </span>
                </div>
                <p
                    className={`text-sm mt-1 ${
                        earned ? "text-text/80" : "text-subtext0"
                    }`}>
                    {achievement.description}
                </p>
            </div>
        </div>
    );
}
