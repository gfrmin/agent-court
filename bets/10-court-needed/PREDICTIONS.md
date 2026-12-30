Filed before the first run.
1. Hostile proposer, 100 edits: "best score wins" and an ordinary 5% test each accept a non-improving edit in >90% of runs; peeking makes the 5% test worse.
2. A fresh betting book per edit with a shrinking error budget stays at or under 5%.
3. The court as coded (one book, never reset) stays under 5% when nothing ever helps, but once a real gain has passed it lets bad edits through more than 5% of the time.
4. A fixed 5% test divided by a KNOWN number of edits is also safe and about as good. If so, betting is needed only when the number of tries or looks is not fixed in advance.
What would count against the court: a simple safe rule matching it on final quality with the number of tries unknown.

Second run, filed after seeing the first and before running this.
First run: 1 held; 2 failed for bet_fresh20 (no shrinking budget; 38-69%) and held for bet_spend; 3 held (27% once gains are large); 4 held, and worse for the court: test_spend needs no known number of edits and matches or beats betting.
5. Take away the trusted count of tries and BOTH the ordinary test and the betting test fail in most runs.
6. Keep the count but let the agent choose when to stop: the ordinary test fails (>20%), betting holds (<=5%).

Third run, filed before running. Attempts linked by task (each edit helps some tasks, hurts others; zero average over all possible tasks).
7. With few tasks and many attempts each, betting pair by pair breaks 5%, as does the ordinary test.
8. One bet per task (average difference on that task) stays <=5%, at a large cost in gains kept.
9. Real v0 attempts resampled by task, no edit at all: betting <=5%.

Fourth run, after review and not a blind prediction: the reviewer had already run the ordinary test on task averages and found it holds at about 5% with more power than betting. Added: that arm; the same arm when the agent may stop from the 20th task on; and the stake cap from gates.ValueBook, which sim3 had left out.
10. The ordinary test on task averages breaks 5% once the agent may choose when to stop; one bet per task does not.
