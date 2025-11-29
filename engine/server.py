"""
WebSocket server for ChoiceScript interpreter.

Provides a WebSocket API for the React frontend to communicate
with the Python ChoiceScript engine. Also serves the static frontend files.
"""

import asyncio
import json
import websockets
from pathlib import Path
from typing import Optional
import threading
import queue
from http.server import HTTPServer, SimpleHTTPRequestHandler
import mimetypes

from .choicescript import Game


class FrontendHandler(SimpleHTTPRequestHandler):
    """Serve static files from the frontend dist folder, game img and audio folders."""
    
    def __init__(self, *args, directory=None, game_directory=None, **kwargs):
        self.frontend_dir = directory
        self.game_dir = game_directory
        super().__init__(*args, directory=directory, **kwargs)
    
    def _serve_game_file(self, subfolder: str, url_prefix: str) -> bool:
        """Serve a file from a game subfolder. Returns True if served."""
        if self.path.startswith(url_prefix) and self.game_dir:
            file_path = Path(self.game_dir) / subfolder / self.path[len(url_prefix):]
            if file_path.exists() and file_path.is_file():
                self.send_response(200)
                content_type, _ = mimetypes.guess_type(str(file_path))
                self.send_header("Content-Type", content_type or "application/octet-stream")
                self.send_header("Content-Length", file_path.stat().st_size)
                self.end_headers()
                with open(file_path, "rb") as f:
                    self.wfile.write(f.read())
                return True
        return False
    
    def do_GET(self):
        # Serve files from img folder if path starts with /img/
        if self._serve_game_file("img", "/img/"):
            return
        # Serve files from audio folder if path starts with /audio/
        if self._serve_game_file("audio", "/audio/"):
            return
        # Serve index.html for root and any non-file paths (SPA routing)
        if self.path == "/" or not Path(self.frontend_dir + self.path).exists():
            self.path = "/index.html"
        return super().do_GET()
    
    def log_message(self, format, *args):
        # Suppress HTTP logs
        pass


class GameSession:
    """Manages a single game session over WebSocket."""
    
    def __init__(self, scenes_path: Path, websocket):
        self.scenes_path = scenes_path
        self.websocket = websocket
        self.game: Optional[Game] = None
        self.response_queue = queue.Queue()
        self.game_thread: Optional[threading.Thread] = None
        self.running = False
        
    async def send(self, msg_type: str, data: dict = None):
        """Send a message to the frontend."""
        message = {"type": msg_type}
        if data:
            message["data"] = data
        await self.websocket.send(json.dumps(message))
    
    def get_metadata(self):
        """Get game metadata by parsing startup."""
        from .choicescript.parser import Parser
        parser = Parser(self.scenes_path)
        startup_data = parser.parse_startup()
        return {
            "title": startup_data.get('title', 'ChoiceScript Game'),
            "author": startup_data.get('author', ''),
            "ifid": startup_data.get('ifid', ''),
            "description": startup_data.get('description', ''),
            "shortDescription": startup_data.get('short_description', '')
        }
    
    def get_achievements(self):
        """Get all achievements and their earned status."""
        if not self.game:
            # If no game is running, parse startup to get achievements
            from .choicescript.parser import Parser
            parser = Parser(self.scenes_path)
            startup_data = parser.parse_startup()
            achievements = startup_data.get('achievements', {})
            earned = []
        else:
            achievements = self.game.achievements
            earned = self.game.earned_achievements
        
        # Build achievement list with earned status
        achievement_list = []
        for codename, data in achievements.items():
            achievement_list.append({
                "codename": codename,
                "title": data.get("title", codename),
                "description": data.get("description", ""),
                "points": data.get("points", 0),
                "visible": data.get("visible", True),
                "earned": codename in earned
            })
        
        return {
            "achievements": achievement_list,
            "totalPoints": sum(a.get("points", 0) for a in achievements.values()),
            "earnedPoints": sum(
                achievements[c].get("points", 0) 
                for c in earned 
                if c in achievements
            )
        }
        
    async def start_game(self):
        """Initialize and start the game."""
        self.game = Game(self.scenes_path)
        self.running = True
        
        # Parse startup to get title/author/ifid before starting
        startup_data = self.game.parser.parse_startup()
        game_title = startup_data.get('title', 'ChoiceScript Game')
        game_author = startup_data.get('author', '')
        game_ifid = startup_data.get('ifid', '')
        game_description = startup_data.get('description', '')
        game_short_description = startup_data.get('short_description', '')
        
        # Set up callbacks
        loop = asyncio.get_event_loop()
        
        def send_and_wait(msg_type, data=None):
            """Send a message and wait for it to complete."""
            future = asyncio.run_coroutine_threadsafe(
                self.send(msg_type, data),
                loop
            )
            # Wait for the send to complete (with timeout)
            future.result(timeout=5.0)
        
        def on_print(text):
            # Check for special stat_chart marker
            if text.startswith("__STAT_CHART__") and "__END_STAT_CHART__" in text:
                # Extract the JSON data
                start = len("__STAT_CHART__")
                end = text.index("__END_STAT_CHART__")
                chart_json = text[start:end]
                try:
                    items = json.loads(chart_json)
                    send_and_wait("stat_chart", {"items": items})
                except json.JSONDecodeError:
                    # Fallback to text
                    send_and_wait("text", {"text": text})
            # Check for image marker
            elif text.startswith("__IMAGE__") and "__END_IMAGE__" in text:
                start = len("__IMAGE__")
                end = text.index("__END_IMAGE__")
                parts = text[start:end].split("|")
                filename = parts[0]
                alignment = parts[1] if len(parts) > 1 else "center"
                send_and_wait("image", {"src": f"/img/{filename}", "alignment": alignment})
            # Check for sound marker
            elif text.startswith("__SOUND__") and "__END_SOUND__" in text:
                start = len("__SOUND__")
                end = text.index("__END_SOUND__")
                filename = text[start:end]
                send_and_wait("sound", {"src": f"/audio/{filename}"})
            else:
                send_and_wait("text", {"text": text})
            
        def on_choice(options):
            options_data = [{"text": opt.text, "visible": True} for opt in options]
            send_and_wait("choice", {"options": options_data})
            # Wait for response from frontend
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return response
            
        def on_input_text(var_name):
            # var_name is the variable name, use it as the prompt
            prompt = f"Enter {var_name.replace('_', ' ')}:"
            send_and_wait("input_text", {"prompt": prompt})
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return str(response)
            
        def on_input_number(min_val, max_val):
            send_and_wait("input_number", {
                "prompt": "Enter a number:",
                "min": min_val,
                "max": max_val
            })
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return int(response)
            
        def on_page_break(text):
            # Check for special ending marker
            if text == "__ENDING__":
                send_and_wait("ending", {"text": "The End"})
            else:
                send_and_wait("page_break", {"text": text})
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
                
        def on_game_end():
            asyncio.run_coroutine_threadsafe(
                self.send("game_end", {}),
                loop
            )
            self.running = False
        
        def on_achieve(codename, achievement):
            asyncio.run_coroutine_threadsafe(
                self.send("achievement_earned", {
                    "codename": codename,
                    "title": achievement.get("title", codename),
                    "description": achievement.get("description", ""),
                    "points": achievement.get("points", 0),
                    "visible": achievement.get("visible", True)
                }),
                loop
            )
            
        self.game.on_print = on_print
        self.game.on_choice = on_choice
        self.game.on_input_text = on_input_text
        self.game.on_input_number = on_input_number
        self.game.on_page_break = on_page_break
        self.game.on_game_end = on_game_end
        self.game.on_achieve = on_achieve
        
        # Send game metadata
        await self.send("game_start", {
            "title": game_title,
            "author": game_author,
            "ifid": game_ifid,
            "description": game_description,
            "shortDescription": game_short_description
        })
        
        # Run game in separate thread
        def run_game():
            try:
                self.game.start()
            except SystemExit:
                pass
            except Exception as e:
                asyncio.run_coroutine_threadsafe(
                    self.send("error", {"message": str(e)}),
                    loop
                )
                
        self.game_thread = threading.Thread(target=run_game, daemon=True)
        self.game_thread.start()
    
    async def start_from_save(self, save_data: dict):
        """Initialize and start the game from a saved state."""
        self.game = Game(self.scenes_path)
        self.running = True
        
        # Set up callbacks
        loop = asyncio.get_event_loop()
        
        def send_and_wait(msg_type, data=None):
            """Send a message and wait for it to complete."""
            future = asyncio.run_coroutine_threadsafe(
                self.send(msg_type, data),
                loop
            )
            future.result(timeout=5.0)
        
        def on_print(text):
            if text.startswith("__STAT_CHART__") and "__END_STAT_CHART__" in text:
                start = len("__STAT_CHART__")
                end = text.index("__END_STAT_CHART__")
                chart_json = text[start:end]
                try:
                    items = json.loads(chart_json)
                    send_and_wait("stat_chart", {"items": items})
                except json.JSONDecodeError:
                    send_and_wait("text", {"text": text})
            # Check for image marker
            elif text.startswith("__IMAGE__") and "__END_IMAGE__" in text:
                start = len("__IMAGE__")
                end = text.index("__END_IMAGE__")
                parts = text[start:end].split("|")
                filename = parts[0]
                alignment = parts[1] if len(parts) > 1 else "center"
                send_and_wait("image", {"src": f"/img/{filename}", "alignment": alignment})
            # Check for sound marker
            elif text.startswith("__SOUND__") and "__END_SOUND__" in text:
                start = len("__SOUND__")
                end = text.index("__END_SOUND__")
                filename = text[start:end]
                send_and_wait("sound", {"src": f"/audio/{filename}"})
            else:
                send_and_wait("text", {"text": text})
            
        def on_choice(options):
            options_data = [{"text": opt.text, "visible": True} for opt in options]
            send_and_wait("choice", {"options": options_data})
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return response
            
        def on_input_text(var_name):
            prompt = f"Enter {var_name.replace('_', ' ')}:"
            send_and_wait("input_text", {"prompt": prompt})
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return str(response)
            
        def on_input_number(min_val, max_val):
            send_and_wait("input_number", {
                "prompt": "Enter a number:",
                "min": min_val,
                "max": max_val
            })
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
            return int(response)
            
        def on_page_break(text):
            if text == "__ENDING__":
                send_and_wait("ending", {"text": "The End"})
            else:
                send_and_wait("page_break", {"text": text})
            response = self.response_queue.get()
            if response is None:
                raise SystemExit()
                
        def on_game_end():
            asyncio.run_coroutine_threadsafe(
                self.send("game_end", {}),
                loop
            )
            self.running = False
        
        def on_achieve(codename, achievement):
            asyncio.run_coroutine_threadsafe(
                self.send("achievement_earned", {
                    "codename": codename,
                    "title": achievement.get("title", codename),
                    "description": achievement.get("description", ""),
                    "points": achievement.get("points", 0),
                    "visible": achievement.get("visible", True)
                }),
                loop
            )
            
        self.game.on_print = on_print
        self.game.on_choice = on_choice
        self.game.on_input_text = on_input_text
        self.game.on_input_number = on_input_number
        self.game.on_page_break = on_page_break
        self.game.on_game_end = on_game_end
        self.game.on_achieve = on_achieve
        
        # Send game metadata
        await self.send("game_start", {
            "title": save_data.get("title", "ChoiceScript Game"),
            "author": self.game.author or "",
            "ifid": save_data.get("ifid", "")
        })
        })
        
        # Run game from saved state in separate thread
        def run_game_from_save():
            try:
                self.game.load_from_dict(save_data)
            except SystemExit:
                pass
            except Exception as e:
                asyncio.run_coroutine_threadsafe(
                    self.send("error", {"message": str(e)}),
                    loop
                )
                
        self.game_thread = threading.Thread(target=run_game_from_save, daemon=True)
        self.game_thread.start()
        
    async def send_stats(self):
        """Run choicescript_stats.txt as a scene and send content to frontend."""
        if not self.game:
            await self.send("stats_content", {"segments": [], "prompt": None})
            return
        
        # Run the stats scene and collect output
        await self.send("stats_content", {
            "segments": [],
            "prompt": None,
            "startScene": True,
            "stats": {**self.game.stats, **self.game.temps}
        })
    
    async def run_stats_scene(self, label: str = None):
        """Execute the stats scene and send output to frontend."""
        if not self.game:
            return
            
        loop = asyncio.get_event_loop()
        segments = []
        current_prompt = None
        
        def on_print(text):
            # Check for special stat_chart marker
            if text.startswith("__STAT_CHART__") and "__END_STAT_CHART__" in text:
                start = len("__STAT_CHART__")
                end = text.index("__END_STAT_CHART__")
                chart_json = text[start:end]
                try:
                    items = json.loads(chart_json)
                    segments.append({"type": "stat_chart", "items": items})
                except json.JSONDecodeError:
                    segments.append({"type": "text", "content": text})
            # Check for image marker
            elif text.startswith("__IMAGE__") and "__END_IMAGE__" in text:
                start = len("__IMAGE__")
                end = text.index("__END_IMAGE__")
                parts = text[start:end].split("|")
                filename = parts[0]
                alignment = parts[1] if len(parts) > 1 else "center"
                segments.append({"type": "image", "src": f"/img/{filename}", "alignment": alignment})
            # Check for sound marker
            elif text.startswith("__SOUND__") and "__END_SOUND__" in text:
                start = len("__SOUND__")
                end = text.index("__END_SOUND__")
                filename = text[start:end]
                segments.append({"type": "sound", "src": f"/audio/{filename}"})
            else:
                # Handle [b]...[/b] formatting
                formatted = text.replace('[b]', '<b>').replace('[/b]', '</b>')
                formatted = formatted.replace('[i]', '<i>').replace('[/i]', '</i>')
                segments.append({"type": "text", "content": formatted})
        
        def on_choice(options):
            nonlocal current_prompt
            options_data = [{"text": opt.text, "visible": True} for opt in options]
            current_prompt = {"type": "choice", "options": options_data}
            # Don't wait - return immediately to collect segments
            raise StatsSceneChoice(options_data)
        
        def on_page_break(text):
            nonlocal current_prompt
            current_prompt = {"type": "page_break", "text": text}
            raise StatsSceneChoice(None)
        
        try:
            # Load and run the stats scene
            from .choicescript.parser import Parser
            from .choicescript.scene import Scene
            
            parser = Parser(self.scenes_path)
            scene_data = parser.load_scene("choicescript_stats")
            
            scene = Scene(
                scene_data=scene_data,
                stats=self.game.stats,
                temps=self.game.temps,
                on_print=on_print,
                on_choice=on_choice,
                on_page_break=on_page_break,
                on_finish=lambda x: None,
                on_goto_scene=lambda x, y: None,
            )
            
            start_line = 0
            if label and label in scene_data.labels:
                start_line = scene_data.labels[label]
            
            scene.execute(start_line, 0)
            
        except StatsSceneChoice:
            pass  # Expected - scene hit a choice or page break
        except Exception as e:
            segments.append({"type": "error", "content": str(e)})
        
        await self.send("stats_content", {
            "segments": segments,
            "prompt": current_prompt,
            "stats": {**self.game.stats, **self.game.temps}
        })
        
    def handle_response(self, data):
        """Handle a response from the frontend."""
        self.response_queue.put(data.get("value"))
    
    def handle_stats_response(self, data):
        """Handle a response from the stats screen."""
        # This will be used for stats scene navigation
        pass
    
    def get_save_data(self) -> dict:
        """Get the current game state for saving."""
        if not self.game:
            return None
        return self.game.save_to_dict()
    
    def load_save_data(self, data: dict) -> bool:
        """Load a saved game state."""
        if not self.game:
            return False
        try:
            self.game.load_from_dict(data)
            return True
        except Exception as e:
            print(f"Error loading save: {e}")
            return False
        
    def stop(self):
        """Stop the game session."""
        self.running = False
        self.response_queue.put(None)


class StatsSceneChoice(Exception):
    """Raised when stats scene hits a choice to stop execution."""
    def __init__(self, options):
        self.options = options


async def handle_connection(websocket, scenes_path: Path):
    """Handle a WebSocket connection."""
    session = GameSession(scenes_path, websocket)
    
    try:
        async for message in websocket:
            data = json.loads(message)
            msg_type = data.get("type")
            
            if msg_type == "start":
                await session.start_game()
            elif msg_type == "response":
                session.handle_response(data)
            elif msg_type == "restart":
                session.stop()
                await asyncio.sleep(0.1)
                session = GameSession(scenes_path, websocket)
                await session.start_game()
            elif msg_type == "get_metadata":
                # Get game metadata without starting the game
                metadata = session.get_metadata()
                await session.send("game_metadata", metadata)
            elif msg_type == "get_stats":
                # Run stats scene from the beginning
                await session.run_stats_scene()
            elif msg_type == "stats_navigate":
                # Navigate to a label in the stats scene
                label = data.get("label")
                await session.run_stats_scene(label)
            elif msg_type == "save_game":
                # Save the current game state
                save_data = session.get_save_data()
                if save_data:
                    await session.send("save_data", {"save": save_data})
                else:
                    await session.send("error", {"message": "No game to save"})
            elif msg_type == "load_game":
                # Load a saved game state
                save_data = data.get("save")
                if save_data:
                    # Stop current game
                    session.stop()
                    await asyncio.sleep(0.1)
                    # Create new session and start from save
                    session = GameSession(scenes_path, websocket)
                    await session.start_from_save(save_data)
                    await session.send("load_success", {})
                else:
                    await session.send("error", {"message": "No save data provided"})
            elif msg_type == "get_achievements":
                # Get all achievements and earned status
                achievements_data = session.get_achievements()
                await session.send("achievements", achievements_data)
                
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        session.stop()


async def main(host: str = "localhost", port: int = 8765, scenes_path: Path = None, frontend_path: Path = None):
    """Start the WebSocket server and optionally the HTTP server for frontend."""
    if scenes_path is None:
        scenes_path = Path(__file__).parent / "scenes"
    
    http_port = 8080
        
    print(f"Starting ChoiceScript WebSocket server...")
    print(f"Scenes path: {scenes_path}")
    print(f"WebSocket: ws://{host}:{port}")
    
    # Start HTTP server for frontend if available
    http_server = None
    if frontend_path and frontend_path.exists():
        # Get game folder from scenes path (parent folder)
        game_dir = str(scenes_path.parent)
        
        def run_http_server():
            handler = lambda *args, **kwargs: FrontendHandler(*args, directory=str(frontend_path), game_directory=game_dir, **kwargs)
            server = HTTPServer((host, http_port), handler)
            server.serve_forever()
        
        http_thread = threading.Thread(target=run_http_server, daemon=True)
        http_thread.start()
        print(f"Frontend: http://{host}:{http_port}")
    
    print("Press Ctrl+C to stop")
    
    async with websockets.serve(
        lambda ws: handle_connection(ws, scenes_path),
        host,
        port
    ):
        await asyncio.Future()  # Run forever


if __name__ == "__main__":
    import sys
    
    scenes_path = Path(__file__).parent / "scenes"
    if len(sys.argv) > 1:
        scenes_path = Path(sys.argv[1])
        
    try:
        asyncio.run(main(scenes_path=scenes_path))
    except KeyboardInterrupt:
        print("\nServer stopped.")
