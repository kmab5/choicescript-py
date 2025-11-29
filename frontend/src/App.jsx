import { useState, useEffect, useRef, useCallback } from "react";
import { useGameSocket } from "./hooks/useGameSocket";
import { useTheme } from "./hooks/useTheme";
import StoryDisplay from "./components/StoryDisplay";
import ChoicePanel from "./components/ChoicePanel";
import InputPanel from "./components/InputPanel";
import StartScreen from "./components/StartScreen";
import GameEndScreen from "./components/GameEndScreen";
import StatsPanel from "./components/StatsPanel";
import SettingsDropdown from "./components/SettingsDropdown";
import AchievementsPanel from "./components/AchievementsPanel";

// Scan localStorage for saved games
function getSavedGames() {
    const saves = [];
    for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith("choicescript_save_")) {
            try {
                const data = JSON.parse(localStorage.getItem(key));
                if (data && data.ifid && data.timestamp) {
                    saves.push({
                        key,
                        title: data.title,
                        ifid: data.ifid,
                        timestamp: data.timestamp,
                        data: data,
                    });
                }
            } catch (e) {
                // Ignore invalid saves
            }
        }
    }
    // Sort by timestamp, newest first
    saves.sort((a, b) => b.timestamp - a.timestamp);
    return saves;
}

function App() {
    const [gameState, setGameState] = useState("idle"); // idle, playing, ended
    const [title, setTitle] = useState("");
    const [author, setAuthor] = useState("");
    const [ifid, setIfid] = useState("");
    const [description, setDescription] = useState("");
    const [shortDescription, setShortDescription] = useState("");
    const [storySegments, setStorySegments] = useState([]);
    const [currentPrompt, setCurrentPrompt] = useState(null);
    const [showStats, setShowStats] = useState(false);
    const [statsData, setStatsData] = useState({
        segments: [],
        prompt: null,
        stats: {},
    });
    const [saveInfo, setSaveInfo] = useState(null); // { timestamp, ifid }
    const [savedGames, setSavedGames] = useState([]); // For start screen
    const [saveStatus, setSaveStatus] = useState(null); // null, 'saving', 'saved'
    const [gameMetadata, setGameMetadata] = useState(null); // { title, author, description, shortDescription }
    const [showAchievements, setShowAchievements] = useState(false);
    const [achievementsData, setAchievementsData] = useState({
        achievements: [],
        totalPoints: 0,
        earnedPoints: 0,
    });
    const [achievementToast, setAchievementToast] = useState(null); // { title, points }
    const storyEndRef = useRef(null);
    const {
        theme,
        setTheme,
        fontSize,
        increaseFontSize,
        decreaseFontSize,
        resetFontSize,
    } = useTheme();

    // Scan for saved games on mount and when returning to idle
    useEffect(() => {
        if (gameState === "idle") {
            setSavedGames(getSavedGames());
        }
    }, [gameState]);

    // Check for existing save when ifid changes
    useEffect(() => {
        if (ifid) {
            const saveKey = `choicescript_save_${ifid}`;
            const savedData = localStorage.getItem(saveKey);
            if (savedData) {
                try {
                    const save = JSON.parse(savedData);
                    if (save.ifid === ifid && save.timestamp) {
                        setSaveInfo({
                            timestamp: save.timestamp,
                            ifid: save.ifid,
                        });
                    } else {
                        setSaveInfo(null);
                    }
                } catch (e) {
                    setSaveInfo(null);
                }
            } else {
                setSaveInfo(null);
            }
        }
    }, [ifid]);

    const handleMessage = useCallback((message) => {
        const { type, data } = message;

        switch (type) {
            case "game_start":
                setTitle(data.title);
                setAuthor(data.author);
                setIfid(data.ifid);
                setDescription(data.description || "");
                setShortDescription(data.shortDescription || "");
                setGameState("playing");
                setStorySegments([]);
                break;

            case "game_metadata":
                // Received metadata without starting game
                setGameMetadata({
                    title: data.title,
                    author: data.author,
                    description: data.description || "",
                    shortDescription: data.shortDescription || "",
                });
                break;

            case "text":
                setStorySegments((prev) => [
                    ...prev,
                    { type: "text", content: data.text },
                ]);
                break;

            case "stat_chart":
                setStorySegments((prev) => [
                    ...prev,
                    { type: "stat_chart", items: data.items },
                ]);
                break;

            case "image":
                setStorySegments((prev) => [
                    ...prev,
                    { type: "image", src: data.src, alignment: data.alignment },
                ]);
                break;

            case "sound":
                // Play sound immediately
                try {
                    const audio = new Audio(data.src);
                    audio
                        .play()
                        .catch((e) =>
                            console.warn("Audio playback failed:", e)
                        );
                } catch (e) {
                    console.warn("Audio error:", e);
                }
                break;

            case "choice":
                setCurrentPrompt({ type: "choice", options: data.options });
                break;

            case "input_text":
                setCurrentPrompt({ type: "input_text", prompt: data.prompt });
                break;

            case "input_number":
                setCurrentPrompt({
                    type: "input_number",
                    prompt: data.prompt,
                    min: data.min,
                    max: data.max,
                });
                break;

            case "page_break":
                setCurrentPrompt({ type: "page_break", text: data.text });
                break;

            case "ending":
                // Show the ending prompt - user can view stats or end game
                setCurrentPrompt({ type: "ending", text: data.text });
                break;

            case "game_end":
                setGameState("ended");
                setCurrentPrompt(null);
                break;

            case "stats_content":
                setStatsData({
                    segments: data.segments || [],
                    prompt: data.prompt || null,
                    stats: data.stats || {},
                });
                break;

            case "save_data":
                // Store save data in localStorage with timestamp
                if (data.save) {
                    const saveWithTimestamp = {
                        ...data.save,
                        timestamp: Date.now(),
                    };
                    const saveKey = `choicescript_save_${
                        data.save.ifid || "game"
                    }`;
                    localStorage.setItem(
                        saveKey,
                        JSON.stringify(saveWithTimestamp)
                    );
                    // Update save info state
                    setSaveInfo({
                        timestamp: saveWithTimestamp.timestamp,
                        ifid: data.save.ifid,
                    });
                }
                // Show success state briefly
                setSaveStatus("saved");
                setTimeout(() => {
                    setSaveStatus(null);
                }, 1200);
                break;

            case "load_success":
                setStorySegments([]);
                setCurrentPrompt(null);
                // The game will send new content as it executes
                break;

            case "achievements":
                setAchievementsData({
                    achievements: data.achievements || [],
                    totalPoints: data.totalPoints || 0,
                    earnedPoints: data.earnedPoints || 0,
                });
                break;

            case "achievement_earned":
                // Update local achievements data
                setAchievementsData((prev) => {
                    const updated = prev.achievements.map((a) =>
                        a.codename === data.codename
                            ? { ...a, earned: true }
                            : a
                    );
                    return {
                        ...prev,
                        achievements: updated,
                        earnedPoints: prev.earnedPoints + (data.points || 0),
                    };
                });
                // Show toast notification
                setAchievementToast({
                    title: data.title,
                    points: data.points,
                });
                // Hide toast after delay
                setTimeout(() => setAchievementToast(null), 4000);
                break;

            case "error":
                console.error("Game error:", data.message);
                setStorySegments((prev) => [
                    ...prev,
                    {
                        type: "error",
                        content: `Error: ${data.message}`,
                    },
                ]);
                break;
        }
    }, []);

    const { connected, send, connect } = useGameSocket(handleMessage);

    // Fetch game metadata on mount (for start screen)
    useEffect(() => {
        if (gameState === "idle" && !gameMetadata) {
            connect(() => {
                send({ type: "get_metadata" });
            });
        }
    }, [gameState, gameMetadata, connect, send]);

    const handleStart = useCallback(() => {
        connect(() => {
            send({ type: "start" });
        });
    }, [connect, send]);

    const handleChoice = useCallback(
        (index) => {
            send({ type: "response", value: index });
            setCurrentPrompt(null);
            setStorySegments([]); // Clear for new page after choice
        },
        [send]
    );

    const handleInput = useCallback(
        (value) => {
            send({ type: "response", value });
            setCurrentPrompt(null);
        },
        [send]
    );

    const handleContinue = useCallback(() => {
        send({ type: "response", value: true });
        setCurrentPrompt(null);
        setStorySegments([]); // Clear for new page
    }, [send]);

    const handleRestart = useCallback(() => {
        setStorySegments([]);
        setCurrentPrompt(null);
        setSaveInfo(null); // Reset save info so it gets re-checked
        setTitle(""); // Reset title so game_start will trigger the save check effect
        setIfid(""); // Reset ifid so game_start will trigger the save check effect
        send({ type: "restart" });
    }, [send]);

    const handleShowStats = useCallback(() => {
        send({ type: "get_stats" });
        setShowStats(true);
    }, [send]);

    const handleCloseStats = useCallback(() => {
        setShowStats(false);
    }, []);

    const handleShowAchievements = useCallback(() => {
        send({ type: "get_achievements" });
        setShowAchievements(true);
    }, [send]);

    const handleCloseAchievements = useCallback(() => {
        setShowAchievements(false);
    }, []);

    // Save game to localStorage
    const handleSaveGame = useCallback(() => {
        setSaveStatus("saving");
        send({ type: "save_game" });
    }, [send]);

    // Load game from localStorage
    const handleLoadGame = useCallback(() => {
        if (!saveInfo || !ifid) return;

        const saveKey = `choicescript_save_${ifid}`;
        const savedData = localStorage.getItem(saveKey);
        if (savedData) {
            try {
                const save = JSON.parse(savedData);
                // Verify save is for current game
                if (save.ifid === ifid) {
                    send({ type: "load_game", save: save });
                }
            } catch (e) {
                console.error("Failed to parse save data:", e);
            }
        }
    }, [send, ifid, saveInfo]);

    // Continue game from a saved state (used on start screen)
    const handleContinueGame = useCallback(
        (saveData) => {
            // Set title and ifid from save so UI updates
            setTitle(saveData.title);
            setIfid(saveData.ifid);
            setSaveInfo({
                timestamp: saveData.timestamp,
                ifid: saveData.ifid,
            });
            // Connect first, then send load command when connected
            connect(() => {
                send({ type: "load_game", save: saveData.data });
            });
        },
        [connect, send]
    );

    return (
        <div className="min-h-screen bg-base flex flex-col relative">
            {/* Saving Overlay */}
            {saveStatus && (
                <div className="fixed inset-0 bg-crust/80 backdrop-blur-sm z-50 flex items-center justify-center">
                    <div className="bg-surface0 rounded-xl p-8 flex flex-col items-center gap-4 shadow-xl">
                        {saveStatus === "saving" ? (
                            <>
                                <div className="w-12 h-12 border-4 border-blue border-t-transparent rounded-full animate-spin" />
                                <p className="text-text font-medium text-lg">
                                    Saving game...
                                </p>
                                <p className="text-subtext0 text-sm">
                                    Please wait
                                </p>
                            </>
                        ) : (
                            <>
                                <div className="w-12 h-12 bg-green/20 rounded-full flex items-center justify-center">
                                    <svg
                                        className="w-7 h-7 text-green"
                                        fill="none"
                                        stroke="currentColor"
                                        viewBox="0 0 24 24">
                                        <path
                                            strokeLinecap="round"
                                            strokeLinejoin="round"
                                            strokeWidth={3}
                                            d="M5 13l4 4L19 7"
                                        />
                                    </svg>
                                </div>
                                <p className="text-text font-medium text-lg">
                                    Game saved!
                                </p>
                            </>
                        )}
                    </div>
                </div>
            )}

            {/* Header */}
            {gameState !== "idle" && (
                <header className="bg-mantle border-b border-surface0 px-6 py-4">
                    <div className="max-w-4xl mx-auto flex items-center justify-between">
                        <div>
                            <h1 className="text-xl font-serif font-bold text-pink">
                                {title}
                            </h1>
                            {author && (
                                <p className="text-sm text-subtext0">
                                    by {author}
                                </p>
                            )}
                        </div>
                        <div className="flex items-center gap-4">
                            <span
                                className={`text-xs px-2 py-1 rounded ${
                                    connected
                                        ? "bg-green/20 text-green"
                                        : "bg-red/20 text-red"
                                }`}>
                                {connected ? "Connected" : "Disconnected"}
                            </span>
                            {gameState === "playing" && (
                                <>
                                    <button
                                        onClick={handleShowStats}
                                        className="text-sm text-subtext0 hover:text-text transition-colors">
                                        Stats
                                    </button>
                                    <button
                                        onClick={handleShowAchievements}
                                        className="text-sm text-subtext0 hover:text-text transition-colors flex items-center gap-1">
                                        <svg
                                            className="w-4 h-4"
                                            fill="currentColor"
                                            viewBox="0 0 24 24">
                                            <path d="M12 15c-3.87 0-7 3.13-7 7h14c0-3.87-3.13-7-7-7zm-1-1h2V9h-2v5zm-2.33-4.1c-.17.21-.1.52.15.64l.63.31c.26.13.56.01.69-.24.15-.28.31-.54.49-.77.34-.44.56-.99.56-1.59 0-1.24-1.01-2.25-2.25-2.25S6.69 8.01 6.69 9.25c0 .6.22 1.15.56 1.59.18.23.34.49.49.77.13.25.43.37.69.24l.63-.31c.25-.12.32-.43.15-.64-.22-.28-.41-.56-.56-.91-.15-.33-.22-.68-.22-1.04 0-.53.43-.97.97-.97s.97.44.97.97c0 .36-.07.71-.22 1.04-.15.35-.34.63-.56.91zM12 1C8.69 1 6 3.69 6 7h2c0-2.21 1.79-4 4-4s4 1.79 4 4h2c0-3.31-2.69-6-6-6z" />
                                        </svg>
                                        Achievements
                                    </button>
                                </>
                            )}
                            <SettingsDropdown
                                theme={theme}
                                setTheme={setTheme}
                                fontSize={fontSize}
                                increaseFontSize={increaseFontSize}
                                decreaseFontSize={decreaseFontSize}
                                resetFontSize={resetFontSize}
                                onRestart={handleRestart}
                                onSave={handleSaveGame}
                                onLoad={handleLoadGame}
                                saveInfo={saveInfo}
                            />
                        </div>
                    </div>
                </header>
            )}

            {/* Main Content */}
            <main className="flex-1 flex flex-col overflow-hidden">
                {gameState === "idle" && (
                    <StartScreen
                        onStart={handleStart}
                        savedGames={savedGames}
                        onContinue={handleContinueGame}
                        metadata={gameMetadata}
                    />
                )}

                {gameState === "playing" && (
                    <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full">
                        {/* Story Area */}
                        <div className="flex-1 overflow-y-auto px-6 py-8">
                            <StoryDisplay segments={storySegments} />
                            <div ref={storyEndRef} />
                        </div>

                        {/* Interaction Panel */}
                        <div className="bg-mantle border-t border-surface0 px-6 py-6">
                            {currentPrompt?.type === "choice" && (
                                <ChoicePanel
                                    options={currentPrompt.options}
                                    onChoice={handleChoice}
                                />
                            )}

                            {currentPrompt?.type === "input_text" && (
                                <InputPanel
                                    key="input-text"
                                    prompt={currentPrompt.prompt}
                                    type="text"
                                    onSubmit={handleInput}
                                />
                            )}

                            {currentPrompt?.type === "input_number" && (
                                <InputPanel
                                    key="input-number"
                                    prompt={currentPrompt.prompt}
                                    type="number"
                                    min={currentPrompt.min}
                                    max={currentPrompt.max}
                                    onSubmit={handleInput}
                                />
                            )}

                            {currentPrompt?.type === "page_break" && (
                                <div className="text-center">
                                    {currentPrompt.text && (
                                        <p className="text-subtext0 italic mb-4">
                                            {currentPrompt.text}
                                        </p>
                                    )}
                                    <button
                                        onClick={handleContinue}
                                        className="btn-primary">
                                        Continue →
                                    </button>
                                </div>
                            )}

                            {currentPrompt?.type === "ending" && (
                                <div className="text-center">
                                    <p className="text-pink font-serif text-xl mb-6">
                                        {currentPrompt.text}
                                    </p>
                                    <div className="flex gap-4 justify-center">
                                        <button
                                            onClick={handleShowStats}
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
                                            onClick={handleContinue}
                                            className="btn-primary">
                                            Finish Game →
                                        </button>
                                    </div>
                                </div>
                            )}

                            {!currentPrompt && gameState === "playing" && (
                                <div className="text-center text-subtext0">
                                    <span className="animate-pulse">
                                        Loading...
                                    </span>
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {gameState === "ended" && (
                    <GameEndScreen
                        title={title}
                        onRestart={handleRestart}
                        onShowStats={handleShowStats}
                        onShowAchievements={handleShowAchievements}
                    />
                )}
            </main>

            {/* Footer */}
            <footer className="bg-crust border-t border-surface0 px-6 py-3">
                <div className="max-w-4xl mx-auto text-center text-xs text-overlay0">
                    Powered by ChoiceScript Python Interpreter
                </div>
            </footer>

            {/* Stats Panel Modal */}
            {showStats && (
                <StatsPanel
                    segments={statsData.segments}
                    prompt={statsData.prompt}
                    stats={statsData.stats}
                    onClose={handleCloseStats}
                    onNavigate={(label) =>
                        send({ type: "stats_navigate", label })
                    }
                />
            )}

            {/* Achievements Panel Modal */}
            {showAchievements && (
                <AchievementsPanel
                    achievements={achievementsData.achievements}
                    totalPoints={achievementsData.totalPoints}
                    earnedPoints={achievementsData.earnedPoints}
                    onClose={handleCloseAchievements}
                />
            )}

            {/* Achievement Toast Notification */}
            {achievementToast && (
                <div className="fixed bottom-24 left-1/2 -translate-x-1/2 z-50 animate-bounce-in">
                    <div className="bg-surface0 border border-green/30 rounded-xl px-6 py-4 shadow-xl flex items-center gap-4">
                        <div className="w-12 h-12 bg-green/20 rounded-lg flex items-center justify-center">
                            <svg
                                className="w-7 h-7 text-green"
                                fill="currentColor"
                                viewBox="0 0 24 24">
                                <path d="M12 15c-3.87 0-7 3.13-7 7h14c0-3.87-3.13-7-7-7zm-1-1h2V9h-2v5zm-2.33-4.1c-.17.21-.1.52.15.64l.63.31c.26.13.56.01.69-.24.15-.28.31-.54.49-.77.34-.44.56-.99.56-1.59 0-1.24-1.01-2.25-2.25-2.25S6.69 8.01 6.69 9.25c0 .6.22 1.15.56 1.59.18.23.34.49.49.77.13.25.43.37.69.24l.63-.31c.25-.12.32-.43.15-.64-.22-.28-.41-.56-.56-.91-.15-.33-.22-.68-.22-1.04 0-.53.43-.97.97-.97s.97.44.97.97c0 .36-.07.71-.22 1.04-.15.35-.34.63-.56.91zM12 1C8.69 1 6 3.69 6 7h2c0-2.21 1.79-4 4-4s4 1.79 4 4h2c0-3.31-2.69-6-6-6z" />
                            </svg>
                        </div>
                        <div>
                            <p className="text-xs text-green uppercase tracking-wide font-semibold">
                                Achievement Unlocked!
                            </p>
                            <p className="text-text font-medium">
                                {achievementToast.title}
                            </p>
                            <p className="text-sm text-subtext0">
                                +{achievementToast.points} points
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default App;
