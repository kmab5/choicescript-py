# Part 6: Polishing and Finalizing

Writing the story is only half the battle. To turn a manuscript into a functional piece of software, you must implement meta-features (like achievements) and rigorously test for bugs.

## 14. Achievements

Achievements are a staple of modern gaming. In ChoiceScript, they serve as rewards for finding secret paths or accomplishing difficult tasks.

### Defining Achievements

Achievements must be defined at the bottom of your `startup.txt` file. You cannot define them in scene files.

**Syntax:**
`*achievement [codename] [visible] [points] [Title]`
`    [Description]`

-   **Codename:** A unique internal ID (no spaces, e.g., `killed_dragon`).
-   **Visible:** `visible` (player can see it before unlocking) or `hidden` (shows as "Hidden Achievement" until unlocked).
-   **Points:** usually 10, but can be any number.
-   **Title:** The name the player sees.
-   **Description:** The text explaining how they got it (indented on the next line).

**Example in `startup.txt`:**

```choicescript
... (End of scene_list) ...

*achievement escaped_dungeon visible 10 Free at Last
    You successfully escaped the dungeon without being seen.

*achievement found_secret hidden 10 Master Detective
    You found the hidden trapdoor in the library.
```

### Granting Achievements

To give the player the achievement during the game, use the `*achieve` command followed by the codename.

**Example in `chapter_one.txt`:**

```choicescript
You slide through the window and land on the grass outside. You made it!
*achieve escaped_dungeon
```

*Note: If a player plays the game again, the `*achieve` command will simply be ignored if they already have the achievement.\*

---

## 15. Testing and Debugging

Testing is crucial to ensure your game works correctly. This engine provides real-time error feedback.

### Runtime Error Messages

When an error occurs during gameplay, the engine will display an error message. Common errors include:

-   **Variable not found:** You tried to use a variable that wasn't created with `*create` or `*temp`.
-   **Invalid indentation:** Your tabs/spaces are inconsistent.
-   **Label not found:** You used `*goto` with a label that doesn't exist.
-   **Falling out of choice:** A `*choice` option doesn't end with `*goto`, `*finish`, or another flow command.

### The `*bug` Command

Use `*bug` to intentionally crash the game with a message if the player reaches code that should be impossible:

```choicescript
*if (gender = "male")
    "Hello sir."
*elseif (gender = "female")
    "Hello ma'am."
*else
    *bug logic error: gender variable is not set correctly.
```

### Testing Tips

1.  **Play through your game regularly** - Click through choices to make sure paths work.
2.  **Check edge cases** - What if a stat is 0? What if a variable is empty?
3.  **Use the browser console** - Press F12 to see JavaScript errors or WebSocket messages.

---

## 16. Best Practices

Writing interactive fiction requires a balance between good prose and clean code.

### 1. Commenting Your Code (`*comment`)

Code that makes sense today might be confusing in six months. Use comments to leave notes for yourself. These lines are ignored by the game engine.

```choicescript
*comment This section checks if the player romanced the Prince.
*if (romance_prince)
    ...
```

### 2. Managing the "Wall of Text"

Reading on a screen (especially a phone) is different from reading a book.

-   **Break it up:** Avoid paragraphs longer than 4-5 sentences.
-   **Use `*page_break`:** Don't make the player scroll endlessly. A good rule of thumb is 1-3 paragraphs per screen.
-   **Formatting:** Use `[i]`italics`[/i]` for emphasis, but don't overuse bold or caps.

### 3. Avoiding "Spaghetti Code"

"Spaghetti Code" is messy, tangled logic that is hard to read.

-   **Use Subroutines:** If you write the same snippet of code (like a combat calculation) more than twice, turn it into a `*gosub`.
-   **Booleans vs. Strings:** Instead of creating `met_bob`, `met_alice`, `met_charlie`, consider a numeric variable or string if they are mutually exclusive.
-   **Indentation Hygiene:** Keep your indentation consistent. If you find yourself indented 10 levels deep (tabs moving way to the right), consider rewriting that section using `*goto` to jump to a new label to reset the indentation level.

### 4. Using the Save System

This engine includes automatic save/load functionality:

-   **Automatic Saves:** Games are saved to browser localStorage using the IFID.
-   **Continue Button:** Players see a "Continue" option on the start screen if they have a save.
-   **Testing Tip:** During development, create a "Debug Menu" at the start to skip to later chapters:

```choicescript
*label startup
*choice
    #Play the game normally.
        *goto prologue
    #Skip to Chapter 3 (Debug).
        *set strength 50
        *set gold 100
        *goto_scene chapter_three
```
