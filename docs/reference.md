# Part 7: Reference

## 17. Cheat Sheet

### Common Commands List

A categorized list of the most frequently used commands in ChoiceScript.

**Game Metadata (startup.txt only)**

-   `*title [name]`: Sets the game title (shown in header and start screen).
-   `*author [name]`: Sets the author name.
-   `*short_description [text]`: Sets a brief tagline (shown as subtitle on start screen).
-   `*description [text]`: Sets a longer description (shown as body on start screen).
-   `*ifid [uuid]`: Sets the unique game identifier (used for save files).
-   `*scene_list`: Defines the order of chapter files.

**Variable Management**

-   `*create [var] [value]`: Creates a global variable (use in `startup.txt` only).
-   `*temp [var] [value]`: Creates a temporary variable for the current scene only.
-   `*set [var] [value]`: Changes the value of a variable.
-   `*delete [var]`: Deletes a temporary variable (rarely used).

**Flow Control**

-   `*choice`: Starts a branching choice list (requires `*goto`).
-   `*fake_choice`: Starts a branching choice list (allows flow-through, no `*goto` needed).
-   `*goto [label]`: Jumps to a specific label in the same file.
-   `*label [name]`: Marks a spot in the code to jump to.
-   `*finish [text]`: Ends the current scene and moves to the next file. Optional button text.
-   `*ending`: Marks the end of the game (shows "The End" with stats option).
-   `*page_break [text]`: Adds a "Next" button and clears the screen.
-   `*line_break`: Forces a new line without starting a new paragraph.
-   `*bug [text]`: Intentionally crashes the game with an error message (for testing).

**Scene Management**

-   `*goto_scene [file] [label]`: Jumps to a specific file (and optionally a label within it).
-   `*gosub [label]`: Jumps to a subroutine and prepares to return.
-   `*gosub_scene [file] [label]`: Jumps to a subroutine in another file.
-   `*return`: Returns from a subroutine to the point where `*gosub` was called.
-   `*params [var1] [var2] ...`: Declares parameters for a subroutine.

**Logic**

-   `*if (condition)`: Runs the indented code if true.
-   `*else`: Runs if the previous `*if` was false.
-   `*elseif (condition)`: Runs if previous `*if` was false, but this condition is true.
-   `*selectable_if (condition)`: Makes a choice option visible but unclickable if false.

**Player Input**

-   `*input_text [var]`: Opens a text input box, stores result in variable.
-   `*input_number [var] [min] [max]`: Opens a number input box with validation.

**Display & Media**

-   `*stat_chart`: Begins the block to display stats (in `choicescript_stats.txt`).
-   `*image [filename] [alignment]`: Displays an image from `mygame/img/`.
-   `*sound [filename]`: Plays an audio file from `mygame/audio/`.
-   `*comment [text]`: Adds a code comment (not shown to player).
-   `*print [expression]`: Outputs the result of an expression.

**Achievements**

-   `*achievement [code] [visibility] [points] [Title]`: Defines an achievement.
-   `*achieve [code]`: Awards an achievement to the player.

**Randomization**

-   `*rand [var] [min] [max]`: Generates a random number between min and max.

---

## Command Line Reference

### Running the Game

```bash
python run.py                    # Start the game
python run.py [path]             # Start with custom scenes path
```

### Testing Commands

```bash
python run.py quicktest          # Validate syntax and references
python run.py randomtest         # Run random playthroughs
python run.py test               # Run both tests
```

**RandomTest Options:**

```bash
python run.py randomtest -i 100        # 100 iterations (default: 10)
python run.py randomtest -s 42         # Set random seed (default: 0)
python run.py randomtest --no-show-choices  # Hide choice output
```

### Math Operators

-   `+` (Add)
-   `-` (Subtract)
-   `*` (Multiply)
-   `/` (Divide)
-   `modulo` (Returns the remainder of division)
-   `%+` (FairMath Add - diminishing returns)
-   `%-` (FairMath Subtract - diminishing returns)

### Logic Operators

-   `=` (Equal to)
-   `!=` (Not equal to)
-   `>` (Greater than)
-   `>=` (Greater than or equal to)
-   `<` (Less than)
-   `<=` (Less than or equal to)
-   `and` (Both conditions must be true)
-   `or` (At least one condition must be true)
-   `not` (Reverses the condition)

---

## 18. Glossary

Definitions of common terms used in the ChoiceScript community.

**Boolean**
A data type that can only be one of two values: `true` or `false`. Used for "flags" (e.g., `has_met_king`, `is_poisoned`).

**Branching**
The act of the story splitting into different paths based on player choices. A "wide" game has many branches; a "linear" game has few.

**CSIDE (The ChoiceScript IDE)**
The unofficial but widely recommended application for writing and testing ChoiceScript games.

**FairMath**
The proprietary math system in ChoiceScript (`%+`, `%-`) that ensures percentage stats never go below 0 or above 100.

**Flow-Through**
When code continues to the next line automatically. `*fake_choice` allows flow-through; `*choice` prevents it (forcing a `*goto`).

**Indentation**
The space at the start of a line of code. ChoiceScript uses indentation to know which code belongs to which block (e.g., inside an `*if` statement or a `*choice` option). You must be consistent (always use tabs OR always use spaces).

**Label**
A named "bookmark" in the code (marked by `*label`). It does not appear to the player but is used by the author to navigate the flow of the game using `*goto`.

**Nesting**
Placing one code block inside another. For example, putting an `*if` statement inside a `*choice` option. Deep nesting can become hard to read.

**Quicktest**
An automated tool included with ChoiceScript that scans code for syntax errors and typos. It does not play the game; it only reads the code.

**Randomtest**
An automated tool that "plays" the game thousands of times by picking random options. It is used to find loop errors and game-crashing bugs.

**String**
A sequence of text characters. Strings are usually wrapped in quotes (e.g., "Hello World").

**Subroutine**
A block of reusable code. Instead of writing the same combat calculation 50 times, you write it once as a subroutine and use `*gosub` to visit it when needed.

**Variable**
A container for data. It has a name (e.g., `strength`) and a value (e.g., `50`). The value can change during the game.
