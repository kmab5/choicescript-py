# Part 4: The Stats Screen

In most games, players need to check their health, inventory, or personality alignment. In ChoiceScript, this is handled entirely within a specific file named `choicescript_stats.txt`.

## 9. Building the Character Sheet

Unlike your scene files (chapters), the stats file is **stateless**. This means the code inside `choicescript_stats.txt` runs fresh every single time the player clicks the "Show Stats" button.

### The `*stat_chart` Command

To display stats visually, you must wrap them in a `*stat_chart` command. You can have multiple charts in the file (e.g., one for Attributes, one for Relationships).

**Basic Syntax:**

```choicescript
*stat_chart
    type variable_name
    type variable_name
```

### Visual Types

There are three primary ways to display data to the player.

#### 1. Text (`text`)

This displays the value exactly as it is. It is best used for Strings (Names, Titles) or simple numbers (Gold, Ammo).

```choicescript
*stat_chart
    text player_name
    text gold
```

-   _Output:_
    -   Arthur
    -   50

**Custom Labels:**
By default, ChoiceScript creates a label based on the variable name (capitalizing the first letter). If you want to change the label text, use strings.

```choicescript
*stat_chart
    text player_name Name
    text gold Gold Coins
```

-   _Output:_
    -   Name: Arthur
    -   Gold Coins: 50

#### 2. Percent (`percent`)

This creates a visual progress bar that fills up from 0% to 100%. It is best used for skills or health.

-   **Requirement:** The variable must be a number between 0 and 100.

```choicescript
*stat_chart
    percent strength
    percent intelligence
```

-   _Output:_ A bar labeled "Strength" filled to the appropriate percentage.

#### 3. Opposed Pair (`opposed_pair`)

This is the signature Choice of Games mechanic. It displays a single bar with two labels on opposite ends (e.g., "Stoic" vs. "Emotional").

-   **How it works:** You only track **one** variable. The game calculates the opposite automatically.
-   **The Math:** If your variable `stoic` is 70, the bar will be 70% filled toward "Stoic" and 30% filled toward "Emotional."

**Syntax:** `opposed_pair variable_name Label_One Label_Two`

```choicescript
*stat_chart
    opposed_pair stoic Stoic Emotional
    opposed_pair light_side Light Dark
```

-   _Note on Variable Names:_ Use the variable that represents the left side (or the "high" side) of the bar.

### Conditional Stats (Hiding Spoilers)

You often don't want players to see a stat until they have discovered it (e.g., don't show a "Magic" bar until the player finds the wizard).

Because `choicescript_stats.txt` runs top-to-bottom every time it is opened, you can use standard `*if` logic to hide charts.

```choicescript
*stat_chart
    text name
    percent health

*if has_met_wizard
    *stat_chart
        percent magic

*if knows_about_secret_society
    *stat_chart
        opposed_pair loyalty Empire Rebellion
```

### Formatting the Stats Screen

You are not limited to just charts. You can add standard text, titles, and line breaks to organize the page.

```choicescript
[b]Character Details[/b]
*line_break
*stat_chart
    text name
    text class

[b]Skills[/b]
*line_break
*stat_chart
    percent archery
    percent swordsmanship
```

### Common Pitfalls

1.  **Do not put story logic here:** Do not put `*set` commands or `*choice` commands in the stats file. It is for **display only**.
2.  **Resetting:** If you define a `*temp` variable in the stats file, it will reset every time the player closes the stats screen. Use `startup.txt` global variables for anything you want to persist.
3.  **Indentation:** Ensure your `text`, `percent`, and `opposed_pair` commands are indented under `*stat_chart`.
