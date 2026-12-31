# Home and away form of players

**Question.** Does a player's own difference between home and away matches carry on into later matches, beyond the league-wide home effect the model already has (1.54 against 1.33 goals) and the strength of the opponent? If it does, how much of an observed split should be believed?

**Data.** Past seasons 2022/23 to 2025/26 (public match files), and this season through the last released round. Past seasons carry the main test; this season alone has too few matches to show an effect.

**Comparison.** Forecast a player's later matches with and without his own earlier split, everything else equal. The split is learned only from matches before the one forecast, within a season and from one season to the next.

**Main measure.** Slope of the later split on the earlier split, on xG plus xA per 90 after removing the league home effect and the opponent, with a 95% range that allows for matches of one player sharing his luck. Second: change in squared error of points per match.

**Smallest effect that matters.** 0.25 points a match for a typical regular attacker, half of the 0.5 band in which two captains count as close.

**Reading.** Range above 0 and effect of at least 0.25 points: worth a model setting. Range above 0 but smaller: a tie-break or a printed reading at most. Range includes 0: print nothing that drives a decision.

**Haaland, descriptive only.** Matches with 5 or more points at home and away; whether one or two opponents make up his totals (totals and means without his best one and two matches, medians); this season and past seasons apart. One player cannot prove a rule.

**Known before the plan.** A quick look at rounds 1 to 15 of this season was made on 2026-12-31: Haaland 6.0 points at home and 7.6 away, xG plus xA per 90 1.05 and 0.60; over 90 regulars about three quarters of the variation in splits is what chance gives.
