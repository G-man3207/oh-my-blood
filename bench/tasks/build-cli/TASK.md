Build a command-line expense tracker in one file, `expenses.py`. Python 3 standard library only.

    python expenses.py [--file PATH] COMMAND

It keeps its data as JSON in PATH, `expenses.json` in the current folder by default. A missing file means no expenses.

- `add AMOUNT CATEGORY [--date YYYY-MM-DD] [--note TEXT]` saves an expense and prints `Added #ID`. IDs count up from 1 and are never used again, not even after a remove. The date defaults to today. The category is saved in lower case. AMOUNT must be greater than 0 and have at most two decimals.
- `list [--category NAME] [--month YYYY-MM]` prints one line per expense, `ID<TAB>DATE<TAB>AMOUNT<TAB>CATEGORY<TAB>NOTE`, sorted by date and then ID. Amounts always have two decimals. The category filter ignores case. It prints nothing if nothing matches.
- `total [--month YYYY-MM]` prints one line per category, `CATEGORY<TAB>AMOUNT`, largest amount first and ties in alphabetical order, and then `TOTAL<TAB>AMOUNT`. Sums must be exact to the cent.
- `remove ID` prints `Removed #ID`.

Any mistake (a bad amount, date, month or command, or an unknown ID) prints a message to stderr, exits with code 2 and changes nothing. If the data file isn't valid JSON, exit with code 2 and leave the file as it is.
