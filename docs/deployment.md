# Part 8: Running and Sharing Your Game

## 1. Running Your Game Locally

This engine makes it easy to run your game during development and for personal use.

### Quick Start

**One-Click Start (Recommended):**

-   **Windows:** Double-click `start.bat`
-   **Linux/macOS:** Run `./start.sh` (may need `chmod +x start.sh` first)

These scripts automatically build the frontend if needed and launch the game.

**Manual Start:**

```bash
python run.py
```

This command:

1. Starts the Python WebSocket server on port 8765
2. Starts an HTTP server on port 8080 to serve the frontend
3. Opens your default browser to `http://localhost:8080`

### Custom Scenes Path

You can specify a different scenes folder:

```bash
python run.py path/to/your/scenes
```

### Development Mode

For active development with hot-reloading:

```bash
# Terminal 1: Start the backend
python run.py

# Terminal 2: Start the frontend dev server
cd frontend
npm run dev
```

Then open `http://localhost:3000` for the development version with fast refresh.

---

## 2. Building for Distribution

To share your game with others, you need to build the frontend:

```bash
cd frontend
npm run build
cd ..
```

This creates optimized files in `frontend/dist/`. Your complete game package includes:

```
your-game/
├── engine/                 # Python engine
├── frontend/dist/          # Built frontend
├── mygame/
│   ├── scenes/             # Your story files
│   ├── img/                # Your images
│   └── audio/              # Your audio files
├── run.py                  # Launcher
└── requirements.txt        # Python dependencies
```

---

## 3. Sharing Your Game

### Option A: Share the Folder

The simplest method is to zip the entire folder and share it:

1. Build the frontend (`npm run build`)
2. Zip the project folder
3. Recipients install Python and run `python run.py`

### Option B: Create an Executable (Advanced)

You can use PyInstaller to create a standalone executable:

```bash
pip install pyinstaller
pyinstaller --onefile run.py
```

Note: You'll need to bundle the `engine/`, `frontend/dist/`, and `mygame/` folders with the executable.

### Option C: Host Online

For web hosting, you would need to:

1. Deploy the Python backend to a server (e.g., Heroku, Railway, or a VPS)
2. Configure WebSocket connections for your hosting environment
3. Serve the frontend files via the same server or a CDN

This is more advanced and requires web hosting knowledge.

---

## 4. Testing Your Game

Before publishing, use the built-in testing tools to validate your game.

### One-Click Test Scripts

The easiest way to test is with the included scripts:

| Script                             | Description                                 |
| ---------------------------------- | ------------------------------------------- |
| `test.bat` / `test.sh`             | Runs QuickTest + 1000 RandomTest iterations |
| `quicktest.bat` / `quicktest.sh`   | Syntax validation only                      |
| `randomtest.bat` / `randomtest.sh` | 1000 random playthroughs                    |

You can pass a custom iteration count: `test.bat 5000` or `./test.sh 5000`

### QuickTest

Validates syntax and ensures all branches are reachable:

```bash
python run.py quicktest
```

QuickTest checks:

-   All commands are valid ChoiceScript syntax
-   All `*goto` references point to existing labels
-   All `*goto_scene` references point to existing scenes
-   All variables are created before use

### RandomTest

Runs multiple random playthroughs to find runtime errors:

```bash
python run.py randomtest
```

**Options:**

```bash
python run.py randomtest --iterations 100   # Run 100 playthroughs
python run.py randomtest --seed 42          # Use specific random seed
python run.py randomtest --no-show-choices  # Hide choice output
```

### Run Both Tests

```bash
python run.py test
```

---

## 5. Game Metadata

Make sure your `startup.txt` includes proper metadata:

```choicescript
*title Your Game Title
*author Your Name
*short_description A brief tagline for your game.
*description A longer description that appears on the start screen.
*ifid xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

**About IFID:**
The IFID (Interactive Fiction IDentifier) is a unique identifier for your game. You can generate one at [TADS IFID Generator](http://www.tads.org/ifidgen/ifidgen) or use any UUID generator. This is used for save file identification.

---

## 6. Pre-Release Checklist

Before sharing your game:

-   [ ] Run `python run.py quicktest` - passes with no errors
-   [ ] Run `python run.py randomtest` - passes with no errors
-   [ ] All scenes are listed in `*scene_list`
-   [ ] `*title` and `*author` are set
-   [ ] `*ifid` is set (for save compatibility)
-   [ ] All images are in `mygame/img/`
-   [ ] All audio files are in `mygame/audio/`
-   [ ] Frontend is built (`npm run build`)
-   [ ] Test the game from start to finish manually
-   [ ] Remove any debug code (like `*set gold 9999`)
