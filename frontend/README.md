# ChoiceScript React Frontend

A modern React + Tailwind CSS frontend for the ChoiceScript Python interpreter.

## Setup

### 1. Install Python WebSocket dependency

From the project root:

```bash
pip install websockets
```

### 2. Install frontend dependencies

```bash
cd frontend
npm install
```

## Running

You need to run both the Python WebSocket server and the React frontend.

### Terminal 1: Start the Python server

From the project root:

```bash
python server.py
```

This starts the WebSocket server on `ws://localhost:8765`

### Terminal 2: Start the React frontend

```bash
cd frontend
npm run dev
```

This starts the Vite dev server on `http://localhost:3000`

## How it works

1. The React frontend connects to the Python backend via WebSocket
2. The Python server runs the ChoiceScript interpreter
3. Story text, choices, and input prompts are sent to the frontend as JSON messages
4. User responses are sent back to continue the game

## Message Protocol

### Server → Client

-   `game_start`: Game metadata (title, author)
-   `text`: Story text to display
-   `choice`: Array of choice options
-   `input_text`: Text input prompt
-   `input_number`: Number input prompt
-   `page_break`: Page break with optional text
-   `game_end`: Game has ended
-   `error`: Error message

### Client → Server

-   `start`: Start a new game
-   `response`: User's response (choice index, text, or number)
-   `restart`: Restart the game

## Building for Production

```bash
cd frontend
npm run build
```

The built files will be in `frontend/dist/`.
