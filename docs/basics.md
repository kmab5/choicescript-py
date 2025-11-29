# Part 2: The Basics

Once your environment is set up, it’s time to start writing. ChoiceScript is designed to look like a standard manuscript with a few special commands sprinkled in.

## 4. Writing Text and Formatting

The majority of your game files will just be text. ChoiceScript handles text formatting very simply.

### Paragraphs and Spacing

You do not need special code for paragraphs. Just press **Enter** twice to leave a blank line. The game engine interprets a blank line as a new paragraph.

-   **Single Line Break:** ChoiceScript ignores single line breaks in the code (it treats them as a space). To force a line break without a new paragraph, use the `*line_break` command, though this is rarely needed in fiction writing.

### Text Styles

ChoiceScript uses square brackets for formatting, not HTML.

-   **Italics:** Wrap text in `[i]` and `[/i]`.
    -   _Code:_ `I [i]really[/i] mean it.` -> _Output:_ I _really_ mean it.
-   **Bold:** Wrap text in `[b]` and `[/b]`.
    -   _Code:_ `[b]Warning:[/b] Do not enter.` -> _Output:_ **Warning:** Do not enter.

### The Page Break (`*page_break`)

This is one of the most common commands. It creates a "Next" button at the bottom of the screen. When the player clicks it, the screen clears, and the next chunk of text loads. You can custom text for the button, too.

```choicescript
The door creaks open, revealing a dark hallway.

*page_break
You step inside.

*page_break Run Away!
You turn and sprint back to the safety of the forest.
```

---

## 5. Variables: Remembering Player Choices

Variables are the memory of your game. If a player finds a key, chooses a name, or loses health, a variable stores that information.

### Creating Variables

You must "create" a variable before you can use it.

-   **Global Variables:** Created using `*create`. These **must** be placed in `startup.txt`. They exist for the entire game (e.g., Health, Gold, Name).
-   **Temporary Variables:** Created using `*temp`. These can be placed in any scene file. They disappear once you leave that file (e.g., `has_spoken_to_guard`).

**Syntax:** `*create [variable_name] [starting_value]`

```choicescript
*create gold 50
*create player_name "Unknown"
*create is_poisoned false
```

### Data Types

There are three main types of data you will store:

1.  **Numbers (Integers):** Used for stats (`strength`, `money`, `ammo`).
2.  **Strings (Text):** Used for names or descriptions. Must be wrapped in quotation marks (`"Bob"`, `"sword"`).
3.  **Booleans (True/False):** Used as "flags" to check if something happened (`met_king`, `door_unlocked`).

### Changing Values (`*set`)

To change a variable during the story, use the `*set` command.

```choicescript
You pick up the coin purse.
*set gold 60
*set gold +10      (Alternative: adds 10 to current value)

"My name is Arthur," you say.
*set player_name "Arthur"

You drink the vial. You don't feel so good...
*set is_poisoned true
```

### Displaying Variables in Text

To show a variable to the player (like saying their name), use the dollar sign and curly braces: `${variable_name}`.

-   **Standard:** `${player_name}` outputs "arthur".
-   **Capitalize First Letter:** `$!{player_name}` outputs "Arthur".
-   **Capitalize All:** `$!!{player_name}` outputs "ARTHUR".

---

## 6. Making Choices

This is the core feature of ChoiceScript. The `*choice` command stops the story and presents the player with a list of buttons.

### The Rules of Indentation

ChoiceScript relies on **indentation**. If your spacing is wrong, the game will crash.

-   Standard indentation is **2 spaces** or **1 tab**.
-   Whatever you choose, **be consistent**. Do not mix tabs and spaces.

### The Basic `*choice`

A standard choice requires three things:

1.  The `*choice` command.
2.  The options (preceded by `#`).
3.  A destination (`*goto`) for every option.

```choicescript
The guard blocks your path. "Halt! Who goes there?"

*choice
    #Attack the guard.
        You draw your sword and lunge!
        *goto combat_scene
    #Try to bribe him (10 Gold).
        You hold out a coin. He looks interested.
        *set gold -10
        *goto enter_city
    #Run away.
        *finish
```

### Labels and Gotos

The `*goto` command tells the game to jump to a specific "bookmark" in the file, called a `*label`.

```choicescript
*label combat_scene
The guard parries your blow! The fight is on.
(Story continues...)
```

### The `*fake_choice` (The Writer's Best Friend)

Standard `*choice` requires you to `*goto` somewhere else. But what if you just want a quick conversation loop that merges back to the main story immediately?

Use `*fake_choice`. It allows the code to "fall through" to the next line without needing a `*goto`.

```choicescript
"What would you like to eat?" the innkeeper asks.

*fake_choice
    #Roast chicken.
        "Excellent choice," he says.
        *set hunger 0
    #Vegetable stew.
        "A healthy choice," he says.
        *set hunger 0
    #Nothing, I'm not hungry.
        "Suit yourself."

The innkeeper wipes down the counter. "Now, about that room..."
```

_In the example above, no matter what you pick, the game continues to "The innkeeper wipes down..."_

### Finishing a Scene

When a chapter is over, use the `*finish` command. This tells the game to close the current file and load the next file listed in your `*scene_list` (in startup.txt).

```choicescript
You walk into the sunset. The first adventure is over.
*finish
```
