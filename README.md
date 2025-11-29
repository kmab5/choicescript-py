# ChoiceScript Python Engine

A modern Python implementation of the ChoiceScript interactive fiction engine with a React/Tailwind frontend.

## Quick Start

### 1. Install Dependencies

```bash
# Python dependencies
pip install -r engine/requirements.txt

# Frontend dependencies
cd frontend
npm install
```

### 2. Create Your Game

Place your ChoiceScript scene files in `mygame/scenes/`. At minimum, you need:

-   `startup.txt` - Your game's entry point with title, author, and scene list
-   Additional scene files as referenced in your `*scene_list`

### 3. Run Your Game

**Development Mode:**

```bash
# Terminal 1: Start the backend
python run.py

# Terminal 2: Start the frontend dev server
cd frontend
npm run dev
```

Then open http://localhost:5173 in your browser.

**Production Mode:**

```bash
# Build the frontend
cd frontend
npm run build

# Run the game (opens browser automatically)
cd ..
python run.py
```

**One-Click Start:**

-   **Windows:** Double-click `start.bat`
-   **Linux/macOS:** Run `./start.sh` (may need `chmod +x start.sh` first)

These scripts automatically build the frontend if needed and start the game.

## Project Structure

```
choicescript-py/
├── engine/                 # Core engine (don't modify)
│   ├── choicescript/       # ChoiceScript interpreter
│   ├── server.py           # WebSocket server
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend (don't modify)
│   ├── src/                # Source code
│   ├── dist/               # Built files (after npm run build)
│   └── package.json        # Node dependencies
├── mygame/                 # YOUR GAME CONTENT
│   ├── scenes/             # Put your .txt scene files here
│   ├── img/                # Game images (icon.png for favicon)
│   └── audio/              # Sound files for *sound command
├── docs/                   # ChoiceScript documentation
├── run.py                  # Game launcher
└── README.md               # This file
```

## Creating Your Game

### startup.txt

Every game needs a `startup.txt` file:

```choicescript
*title My Awesome Game
*author Your Name
*short_description The short description of Your Awesome Game
*description A bigger, more fleshed out description of the story and plot of how your awesome game progresses.

*scene_list
    startup
    chapter1
    chapter2
    ending

*create health 100
*create gold 50

Welcome to my game!

*choice
    #Start the adventure
        *goto_scene chapter1
    #Read the manual
        *goto instructions
```

### Scene Files

Create additional `.txt` files for each scene in your game. Reference them in your `*scene_list`.

See the `docs/` folder for complete ChoiceScript documentation.

## Features

-   Full ChoiceScript compatibility
-   Save/Load game progress
-   Dark/Light/Sepia themes
-   Adjustable font size
-   Stats screen support
-   Achievement system
-   Image and sound support
-   Modern responsive design
-   Built-in testing tools (QuickTest & RandomTest)

## Custom Scenes Path

You can specify a different scenes folder:

```bash
python run.py path/to/your/scenes
```

## Testing Your Game

Validate your game before publishing:

**One-Click Testing (Recommended):**

-   `test.bat` / `test.sh` - Runs QuickTest + 1000 RandomTest iterations
-   `quicktest.bat` / `quicktest.sh` - Syntax validation only
-   `randomtest.bat` / `randomtest.sh` - 1000 random playthroughs

**Manual Testing:**

```bash
python run.py quicktest              # Validate syntax
python run.py randomtest             # Random playthroughs (default: 10)
python run.py randomtest -i 1000     # 1000 iterations
python run.py test                   # Run both tests
```

## License

MIT License - See LICENSE file for details.
