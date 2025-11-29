# Part 3: Logic and Flow

Now that you can store variables (Part 2), you need to use them. Logic commands allow your game to check those variables and decide whether to show a specific scene, give the player a reward, or kill their character.

## 7. Controlling the Narrative (If/Else)

The most fundamental command in coding is the "If" statement. It checks a condition. If the condition is true, the indented code runs. If it is false, the code is skipped.

### The Basic `*if`

Use this to show text only to specific players.

```choicescript
You walk into the tavern.
*if strength > 50
    The bartender looks at your muscles and nervously cleans a glass.
*if strength <= 50
    The bartender sneers at you.
```

### The `*else` and `*elseif` Chain

Instead of writing multiple `*if` statements, it is cleaner to use an `*if / *elseif / *else` chain.

-   **`*if`**: The first check.
-   **`*elseif`**: Checked only if the previous `*if` failed. You can have as many of these as you want.
-   **`*else`**: The "catch-all." If none of the above were true, run this.

```choicescript
*if gold > 100
    You buy the fancy sword.
    *set has_sword true
*elseif gold > 50
    You buy the rusty dagger.
    *set has_dagger true
*else
    You cannot afford a weapon. You leave empty-handed.
```

### Comparison Operators

These are the symbols used to compare numbers and variables:

-   `=` : Equal to (Works for numbers and text: `name = "Bob"`)
-   `!=` : Not equal to
-   `>` : Greater than
-   `<` : Less than
-   `>=` : Greater than or equal to
-   `<=` : Less than or equal to

### Boolean Logic (Complex Checks)

Sometimes you need to check two things at once. You can use `and`, `or`, and `not`.

-   **Important:** You **must** use parentheses `( )` around each condition when mixing operators, or ChoiceScript will return an error.

```choicescript
*if (strength > 60) and (has_sword)
    You swing the heavy blade with ease, cleaving the goblin in two!

*if (is_poisoned) or (health < 10)
    You are too weak to fight. You collapse.

*if not(met_king)
    "Who are you?" the King asks.
```

### Nesting (The Indentation Ladder)

You can put an `*if` statement _inside_ another `*if` statement, or inside a `*choice`. This is called **Nesting**.

-   **The Rule:** Every time you nest, you must add another level of indentation (tab or spaces).

```choicescript
*choice
    #Open the chest.
        You lift the lid.
        *if has_key
            The lock clicks open! You found 50 gold.
            *set gold +50
        *else
            It is locked tight. You need a key.
        *goto next_room
    #Leave it alone.
        *goto next_room
```

---

## 8. Advanced Choice Options

You can apply logic directly to the options within a `*choice` or `*fake_choice` command. This creates a dynamic interface where options appear, disappear, or gray out based on player stats.

### `*selectable_if` (The "Gray Out")

This displays the option to the player but makes it unclickable. It is excellent for showing players what they _could_ have done if their stats were higher.

```choicescript
The boulder blocks the path.

*fake_choice
    #Walk around it.
        It takes a while, but you get past.
    *selectable_if (strength > 70) #Push the boulder out of the way.
        You heave the rock aside, revealing a secret tunnel!
        *goto secret_tunnel
```

_Result:_ If strength is 50, the player sees "Push the boulder..." but it is gray text and cannot be clicked.

### `*if` inside Choice (The "Hidden Option")

If you place a standard `*if` on the line _before_ an option, that option will be completely invisible unless the condition is met.

```choicescript
"How can I help you?" the merchant asks.

*fake_choice
    #I'd like to buy an apple.
        "That will be one coin."
    *if (is_thief)
        #I'd like to sell these "found" goods.
            The merchant winks. "Step into the back room."
```

_Result:_ Only players with the `is_thief` variable set to true will even know the fencing option exists.

### Managing Loops: `*allow_reuse` and `*disable_reuse`

When using `*choice` for conversations (where the player can ask multiple questions before leaving), you need to manage which options remain available.

-   **Default Behavior:** In a `*fake_choice`, options remain clickable forever. In a standard `*choice` that loops back to a label, options remain clickable.
-   **`*disable_reuse`**: After the player clicks this option once, it turns gray (unclickable) if they return to this choice menu.
-   **`*hide_reuse`**: After the player clicks this option once, it disappears entirely.
-   **`*allow_reuse`**: Explicitly tells the game "let the player click this as many times as they want" (useful for overrides).

**Example: A Conversation Loop**

```choicescript
*label detective_questions
"What do you want to know?" the witness asks.

*choice
    *disable_reuse #Where were you last night?
        "I was at home!"
        *goto detective_questions
    *disable_reuse #Do you own a gun?
        "I... I might."
        *goto detective_questions
    *hide_reuse #Did you kill him?
        "NO!" he screams.
        *goto detective_questions
    #I have no more questions.
        "Fine, goodbye."
        *finish
```

_In this example, the player can ask the questions in any order. Once asked, the options gray out (or hide), forcing the player eventually to choose "I have no more questions."_
