# Part 5: Advanced Mechanics

Once you have mastered branching text, you can start building actual game systems. This requires math, data structures, and the ability to reuse code.

## 10. Math and Numbers

ChoiceScript handles basic arithmetic like most calculators, but it also includes a unique system called "FairMath" designed specifically for percentage-based RPG stats.

### Basic Arithmetic

You can perform standard math operations inside `*set` or `*if` commands.

-   `+` (Add)
-   `-` (Subtract)
-   `*` (Multiply)
-   `/` (Divide)
-   `modulo` (Remainder division)

**Syntax:** `*set variable [operator] number`

```choicescript
*set gold + 10
*set gold - 5
*set damage (strength * 2)
*set arrows / 2
```

_Note: ChoiceScript does not support decimals (floats). Numbers are rounded down to the nearest integer._

### FairMath (`%+` and `%-`)

This is a feature unique to ChoiceScript. It is used to keep stats between 0 and 100 without ever crossing those boundaries. It also applies "diminishing returns."

-   **`%+` (Fair Add):** The higher the stat, the harder it is to raise it.
    -   If you have 10% Strength and add `%+ 20`, you gain a lot.
    -   If you have 90% Strength and add `%+ 20`, you gain very little.
-   **`%-` (Fair Subtract):** The lower the stat, the harder it is to lower it further.

**Why use it?** It prevents a stat from ever going above 100 or below 0, which breaks game balance.

```choicescript
*set strength %+ 20
*set strength %- 10
```

### Randomization (`*rand`)

To generate a random number (for dice rolls or damage variance), use the `*rand` command.

**Syntax:** `*rand variable_name min_number max_number`

```choicescript
*temp die_roll
*rand die_roll 1 6

You rolled a ${die_roll}.
*if die_roll = 6
    Critical Hit!
```

---

## 11. Subroutines and Scene Management

As your game grows, you will find yourself typing the same code over and over (e.g., a combat calculation or a "Check Inventory" script). Subroutines allow you to write code once and run it from anywhere.

### Local Subroutines (`*gosub` and `*return`)

This jumps to a specific label, runs the code, and then **returns** to exactly where it left off.

```choicescript
You encounter a goblin.
*gosub calculate_damage
You hit the goblin for ${damage} damage.
*finish

*label calculate_damage
*if sword_equipped
    *set damage 10
*else
    *set damage 2
*return
```

### Global Subroutines (`*gosub_scene`)

This works like `*gosub`, but it can pull code from a completely different file. This is perfect for complex systems stored in a dedicated file (e.g., `mechanics.txt`).

**Syntax:** `*gosub_scene [filename] [label]`

```choicescript
*gosub_scene combat_system attack_check
```

### Moving Between Scenes (`*goto_scene`)

Unlike `*finish` (which goes to the _next_ scene in your list), `*goto_scene` jumps to a specific file immediately. This is one-way; it does not return.

**Syntax:** `*goto_scene [filename] [optional_label]`

```choicescript
*goto_scene chapter_two
*goto_scene chapter_three dungeon_entrance
```

### Parameters (Arguments)

You can pass data into a subroutine.

1.  Use `*params` at the start of your subroutine label.
2.  Pass arguments when calling the `*gosub`.

```choicescript
*gosub heal_player 50

...

*label heal_player
*params amount
*set health + amount
You were healed for ${amount} points.
*return
```

---

## 12. String Manipulation and Arrays

ChoiceScript is a text engine, so manipulating text is a core strength.

### Concatenation (`&`)

You can join two pieces of text (strings) together using the ampersand `&`.

```choicescript
*create first_name "John"
*create last_name "Doe"
*create full_name ""

*set full_name first_name & (" " & last_name)
```

_Output of `${full_name}`: "John Doe"_

### Simulated Arrays (The Bracket Syntax)

ChoiceScript does not have "true" arrays (lists) like JavaScript or Python. Instead, it simulates them using variable names ending in numbers and bracket notation.

To create a list of items, you manually create variables: `item_1`, `item_2`, `item_3`.

You can then access them using a counter variable inside brackets `[]`.

```choicescript
*create item_1 "Potion"
*create item_2 "Sword"
*create item_3 "Shield"
*create current_slot 2

You pull out your ${item[current_slot]}.
```

_Output: You pull out your Sword._
_(Because `current_slot` is 2, the game looks for `item_2`.)_

### Player Input

To let the player type their own name or enter a number.

-   **`*input_text`**: Opens a text box.
-   **`*input_number`**: Opens a number-only box.

```choicescript
"What is your name?" asks the guard.
*input_text name

"How much gold do you wager?"
*input_number bet_amount 1 gold
```

_Note: The arguments for input_number are `variable`, `min`, `max`._

---

## 13. Images and Sound

While ChoiceScript is text-based, you can enhance the atmosphere with media.

### Images (`*image`)

You can display images inline with the text.

-   **Location:** Images must be placed in your `mygame/img/` folder.
-   **Syntax:** `*image [filename] [alignment]`

```choicescript
You arrive at the castle.
*image castle.jpg center
```

_Alignment options: `left`, `center`, `right` (default: `center`)._

**Example with alignment:**

```choicescript
*image hero_portrait.png left
The hero stands ready for battle.

*image treasure_chest.png right
A glittering chest catches your eye.
```

### Sound (`*sound`)

You can play background music or sound effects.

-   **Location:** Audio files must be placed in your `mygame/audio/` folder.
-   **Supported formats:** MP3, WAV, OGG (browser-dependent)

```choicescript
*sound explosion.mp3
The building shakes as the bomb goes off!

*sound background_music.mp3
```

**Note:** Modern browsers may block audio from auto-playing until the user interacts with the page. The first click (like starting the game) typically enables audio.

---

## 14. Achievements

You can reward players for discovering secrets, completing challenges, or making specific choices with the achievement system.

### Defining Achievements (`*achievement`)

Achievements are defined in `startup.txt` before `*scene_list`. Each achievement needs a unique codename, visibility setting, point value, and title. The description goes on the next line, indented.

**Syntax:**

```choicescript
*achievement codename visibility points Title
    Description of the achievement.
```

**Parameters:**

-   **codename:** A unique identifier (no spaces, lowercase recommended)
-   **visibility:** `visible` (shown in achievement list even when locked) or `hidden` (only shown after earned)
-   **points:** Numeric point value (used for total score)
-   **Title:** The display name shown to players

**Example:**

```choicescript
*title My Adventure Game
*author Your Name

*achievement treasure_hunter visible 50 Treasure Hunter
    Found all hidden treasures in the dungeon.

*achievement secret_ending hidden 100 The True End
    Discovered the secret ending.

*achievement speed_run visible 25 Speed Runner
    Completed the game in under 30 choices.

*scene_list
    prologue
    chapter1
    chapter2
```

### Awarding Achievements (`*achieve`)

When a player accomplishes something worthy of an achievement, use `*achieve` with the codename.

**Syntax:** `*achieve codename`

```choicescript
*if found_treasure
    *achieve treasure_hunter
    You found the legendary treasure!
```

**Notes:**

-   Achievements can only be earned once per playthrough
-   The player sees a toast notification when they earn an achievement
-   Achievements are saved with the game state

### Viewing Achievements

Players can view their achievements anytime during gameplay by clicking the "Achievements" button in the navigation bar. The achievements panel shows:

-   **Unlocked achievements:** Displayed with a green highlight and the points earned
-   **Locked visible achievements:** Shown with a lock icon (to give players goals)
-   **Hidden achievements:** Only the count is shown until earned
-   **Progress bar:** Shows total points earned vs total possible points

### Tips for Good Achievement Design

1. **Mix visibility:** Use `visible` for goals players should aim for, `hidden` for surprises
2. **Varied difficulty:** Include easy achievements (for engagement) and hard ones (for replayability)
3. **Meaningful rewards:** Award achievements for interesting discoveries, not just progress
4. **Clear titles:** Make achievement names hint at what's required without giving too much away
