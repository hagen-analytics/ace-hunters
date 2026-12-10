# Ace Hunters: which hitters hold up against elite pitching?

I wanted to find the true best hitters by looking at how they do against the best pitchers. This project ranks MLB hitters against "aces" from 2024 to 2026, then checks whether doing well against aces is a skill that carries over.

## What I found

1. **Every group of hitters gets worse against aces.** League xwOBA is .325 against everyone else and .276 against aces.
2. **The best hitters against aces are mostly the best hitters.** Judge, Soto, Alvarez and Ohtani lead.
3. **A special knack for hitting aces did not repeat.** A hitter's edge against aces in one season told us nothing good about the next (r = -0.15). Overall hitting did repeat (r = 0.64).
4. **To predict who will hit aces next season, use overall hitting.** It tracked next season's results against aces far better than this season's results against aces did.

| Predicting next season's xwOBA against aces from | Correlation | 95% interval |
|---|---|---|
| This season against aces | 0.15 | 0.01 to 0.29 |
| This season against all pitching | 0.43 | 0.28 to 0.54 |

Based on 263 pairs of back to back seasons from 168 hitters with at least 80 plate appearances against aces. Intervals come from resampling hitters.

![Overall hitting repeats from season to season, the edge against aces does not](results/figures/repeatability.png)

## Leaderboard

Best against aces, 2024 to 2026, hitters with 1,000 or more plate appearances. "Ace xwOBA" is an estimate that blends each hitter's results against aces with what the rest of their hitting predicts.

| Rank | Hitter | Ace xwOBA | Adjusted xwOBA, all pitching |
|---|---|---|---|
| 1 | Aaron Judge | .407 | .456 |
| 2 | Juan Soto | .398 | .438 |
| 3 | Yordan Alvarez | .388 | .424 |
| 4 | Shohei Ohtani | .383 | .424 |
| 5 | Bobby Witt Jr. | .348 | .384 |
| 6 | Vladimir Guerrero Jr. | .340 | .379 |
| 7 | Corey Seager | .336 | .382 |
| 8 | Willson Contreras | .335 | .367 |
| 9 | Fernando Tatis Jr. | .333 | .378 |
| 10 | Ketel Marte | .332 | .377 |

![Each hitter against aces and against everyone else](results/figures/ace_split.png)

Teoscar Hernández and Jeremy Peña have lost the least against aces, and Kyle Schwarber has lost the most. Read those as a record of what happened, not a forecast, because of finding 3.

## How it works

**Rating pitchers.** Each pitcher gets an expected xwOBA allowed for each season, built half from xwOBA allowed and half from strikeout rate minus walk rate. The previous season counts at half weight, and small samples are pulled toward league average. I chose this over FIP because FIP swings a lot on home run luck.

**Aces.** The best rated pitchers who together cover 20% of plate appearances. That is about 100 pitchers a season.

**Rating hitters.** Each hitter is compared with the league against the same kind of pitching: aces and everyone else. The adjustment for opponents turned out to be tiny. No regular moved by more than 3 points of xwOBA.

## Limitations

- Batter handedness and ballpark are not controlled.
- Pitchers are rated using the same season being studied, so a hitter's own results slightly affect the ratings of pitchers they faced.
- The pull toward a hitter's baseline (150 plate appearances) was my choice, not fitted. The repeat test suggests it should be much stronger, so the ace estimates still give too much credit to past results against aces.
- The repeat test covers only two season to season steps. A longer history could find a small skill that this misses.
- Requiring 80 plate appearances against aces means the test covers regulars, not part time players.

## Run it yourself

```bash
pip install -r requirements.txt
python src/ace.py links
```

Open `data/links.html`, click each link and move the CSV files into `data/`. Run `python src/ace.py links` again to get the hitter links, download those too, then:

```bash
python src/ace.py run
pytest
```

Ten files in all. The code never contacts any website.

## Data

Data comes from [Baseball Savant](https://baseballsavant.mlb.com), MLB's Statcast site, downloaded by hand in December 2026. The data is not included in this repository. Only my own summaries and charts are shared, for study and not for sale. Use of Baseball Savant is covered by [MLB's terms of use](https://www.mlb.com/official-information/terms-of-use), so anyone running this code should read them and download their own copy.

MLB and team names and marks belong to their owners. Player names are used only to report results. This project is not affiliated with or endorsed by Major League Baseball, MLB Advanced Media or any team.

## Credits

None of these measures are mine.

- **wOBA** was created by Tom Tango and used in *The Book: Playing the Percentages in Baseball* by Tango, Mitchel Lichtman and Andrew Dolphin. [FanGraphs explains it well](https://library.fangraphs.com/offense/woba/).
- **xwOBA** is a Statcast measure from MLB Advanced Media, as published on Baseball Savant.
- **FIP**, which I considered and set aside, is Tom Tango's measure, building on Voros McCracken's research on pitching independent of defense.
- **Software:** [pandas](https://pandas.pydata.org), [NumPy](https://numpy.org), [Matplotlib](https://matplotlib.org) and [pytest](https://pytest.org), all open source.
- **AI:** I built this with Claude, made by Anthropic, which helped write the code, the analysis and this write-up.
