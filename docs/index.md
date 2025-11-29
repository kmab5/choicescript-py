# Part 1: Getting Started

## 1. Introduction

### What is ChoiceScript?

ChoiceScript is a simplified programming language designed specifically for writing multiple-choice interactive novels (text-based games). Unlike standard programming languages (like Python or C++), ChoiceScript is optimized for writers. If you can write a sentence and manage a basic list, you can write in ChoiceScript.

**Key Features:**

-   **Text-First Design:** Focuses on narrative flow rather than complex rendering loops.
-   **Stat-Based Gaming:** Easily tracks player stats (Health, Charisma, Gold) to influence the story.
-   **Modern Interface:** Features a responsive React frontend with theme support (dark/light/sepia).
-   **Save/Load:** Built-in save and load functionality using browser localStorage.

### About This Engine

This is a Python implementation of the ChoiceScript interpreter with a modern React frontend. It provides:

-   Full ChoiceScript compatibility
-   A beautiful, responsive web interface
-   Dark, light, and sepia themes
-   Adjustable font sizes
-   Automatic save/load functionality
-   Stats screen support
-   Achievement system
-   Image and sound support
-   Built-in testing tools (QuickTest & RandomTest)

### Prerequisites

To run games with this engine, you need:

-   **Python 3.8+** installed on your system
-   **Node.js 16+** (for building the frontend, or use the pre-built version)
-   A text editor (VS Code recommended with the ChoiceScript extension)

---

## 2. Installation and Environment Setup

### Quick Start

1.  **Install Python dependencies:**

    ```bash
    pip install -r engine/requirements.txt
    ```

2.  **Install frontend dependencies (first time only):**

    ```bash
    cd frontend
    npm install
    npm run build
    cd ..
    ```

3.  **Run your game:**

    ```bash
    python run.py
    ```

    This opens your game in the browser automatically.

    **Or use the one-click scripts:**

    -   **Windows:** Double-click `start.bat`
    -   **Linux/macOS:** Run `./start.sh`

### The Folder Structure

Understanding the folder hierarchy is essential:

```
choicescript-py/
├── engine/                 # Core engine (don't modify)
│   ├── choicescript/       # ChoiceScript interpreter
│   └── server.py           # WebSocket server
├── frontend/               # React frontend (don't modify)
│   ├── src/                # Source code
│   └── dist/               # Built files
├── mygame/                 # YOUR GAME CONTENT
│   ├── scenes/             # Your .txt scene files
│   ├── img/                # Images (icon.png for favicon)
│   └── audio/              # Sound files
├── docs/                   # This documentation
└── run.py                  # Game launcher
```

**Key Folders:**

-   **`mygame/scenes/`**: This is where your actual writing lives. All your `.txt` files go here.
-   **`mygame/img/`**: Place images here for the `*image` command. Put `icon.png` here for the favicon.
-   **`mygame/audio/`**: Place audio files here for the `*sound` command.

> **Pro Tip for VS Code Users:** Install the "ChoiceScript Language" extension. This provides syntax highlighting which makes reading your files much easier. Add custom commands to `.vscode/settings.json` if needed.

---

## 3. The Anatomy of a Game

A ChoiceScript game is not one giant file. It is a collection of text files working together. There are three specific file types you must understand.

### 1. `startup.txt` (The Brain)

This is the most important file in your `scenes` folder. It is the first file the game loads.

-   **Purpose:** It initializes global variables (stats), defines the list of chapters, and usually contains the Intro/Prologue of your story.
-   **Key Command:** `*scene_list`. You must list every text file in your game here, or the game will not know they exist.

**Example `startup.txt`:**

```choicescript
*title The Haunted Tower
*author Jane Doe
*short_description A gothic adventure of mystery and danger.
*description You are a lone traveler who stumbles upon an abandoned tower. What secrets lie within? Will you uncover the truth, or become another lost soul?
*ifid 12345678-1234-1234-1234-123456789abc

*scene_list
    startup
    chapter_one
    chapter_two
    ending

*create strength 10
*create leadership 10
*create gold 0

Welcome to the game. You stand before a dark tower...
```

**New metadata commands:**

-   `*short_description`: Shown as subtitle on the start screen
-   `*description`: Shown as body text on the start screen
-   `*ifid`: A unique identifier for your game (used for save files)

### 2. `choicescript_stats.txt` (The Character Sheet)

This file controls what the player sees when they click the "Show Stats" button in the game menu. It does not contain story text; it only contains visual charts.

**Example `choicescript_stats.txt`:**

```choicescript
*stat_chart
    percent strength
    percent leadership
    text gold
```

### 3. Scene Files (The Body)

These are your chapters (e.g., `chapter_one.txt`, `dungeon_scene.txt`).

-   **Naming:** Filenames must contain **no spaces** (use underscores `_`) and should be all lowercase.
-   **Extension:** They must end in `.txt`.
-   **Flow:** You move between these files using commands like `*finish` (which goes to the next scene in the list) or `*goto_scene {filename}`.

### Summary of Workflow

1.  Open `startup.txt`.
2.  Define your variables (`*create`).
3.  Add your scene files to the `*scene_list`.
4.  Write your story.
5.  Run the game (click `index.html` or "Run" in CSIDE) to test.
