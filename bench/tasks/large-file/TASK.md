`rates.py` holds the shipping prices for every country and service. Four of them changed:

1. Norway, economy: the base price is now 7.40, and orders of 100 or more ship for free.
2. Switzerland, express: each started kilogram above 5 now costs 2.35 more, not 1.95.
3. Japan, standard: parcels over 20 kg are no longer accepted. Raise `TooHeavy(20)` as other functions do.
4. Brazil, express: remote areas now add 14 percent to the price instead of a fixed amount. Round to two decimals like the rest.

Change only these four functions.
