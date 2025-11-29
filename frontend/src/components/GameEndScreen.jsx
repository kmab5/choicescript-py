export default function GameEndScreen({
    title,
    onRestart,
    onShowStats,
    onShowAchievements,
}) {
    return (
        <div className="flex-1 flex items-center justify-center p-8">
            <div className="text-center max-w-lg animate-fade-in">
                <div className="mb-8">
                    <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-gradient-to-br from-pink via-mauve to-blue flex items-center justify-center">
                        <svg
                            className="w-10 h-10 text-base"
                            fill="currentColor"
                            viewBox="0 0 20 20">
                            <path
                                fillRule="evenodd"
                                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                                clipRule="evenodd"
                            />
                        </svg>
                    </div>

                    <h2 className="text-3xl font-serif font-bold text-pink mb-2">
                        The End
                    </h2>
                    <p className="text-subtext0 italic">{title}</p>
                </div>

                <div className="mb-8">
                    <div className="w-24 h-1 bg-gradient-to-r from-transparent via-surface1 to-transparent mx-auto" />
                </div>

                <p className="text-text mb-8">
                    Thank you for playing! Your journey through this story has
                    come to an end.
                </p>

                <div className="flex gap-4 justify-center flex-wrap">
                    <button
                        onClick={onShowStats}
                        className="btn-secondary inline-flex items-center gap-2">
                        <svg
                            className="w-5 h-5"
                            fill="none"
                            stroke="currentColor"
                            viewBox="0 0 24 24">
                            <path
                                strokeLinecap="round"
                                strokeLinejoin="round"
                                strokeWidth={2}
                                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                            />
                        </svg>
                        View Final Stats
                    </button>
                    <button
                        onClick={onShowAchievements}
                        className="btn-secondary inline-flex items-center gap-2">
                        <svg
                            className="w-5 h-5"
                            fill="currentColor"
                            viewBox="0 0 24 24">
                            <path d="M12 15c-3.87 0-7 3.13-7 7h14c0-3.87-3.13-7-7-7zm-1-1h2V9h-2v5zm-2.33-4.1c-.17.21-.1.52.15.64l.63.31c.26.13.56.01.69-.24.15-.28.31-.54.49-.77.34-.44.56-.99.56-1.59 0-1.24-1.01-2.25-2.25-2.25S6.69 8.01 6.69 9.25c0 .6.22 1.15.56 1.59.18.23.34.49.49.77.13.25.43.37.69.24l.63-.31c.25-.12.32-.43.15-.64-.22-.28-.41-.56-.56-.91-.15-.33-.22-.68-.22-1.04 0-.53.43-.97.97-.97s.97.44.97.97c0 .36-.07.71-.22 1.04-.15.35-.34.63-.56.91zM12 1C8.69 1 6 3.69 6 7h2c0-2.21 1.79-4 4-4s4 1.79 4 4h2c0-3.31-2.69-6-6-6z" />
                        </svg>
                        Achievements
                    </button>
                    <button
                        onClick={onRestart}
                        className="btn-primary inline-flex items-center gap-2">
                        <svg
                            className="w-5 h-5"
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
                        Play Again
                    </button>
                </div>

                <p className="text-overlay0 text-sm mt-8">
                    Different choices lead to different outcomes
                </p>
            </div>
        </div>
    );
}
