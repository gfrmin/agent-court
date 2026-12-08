# knight1986

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: AN EXPERIMENTAL EVALUATION OF THE ASSUMPTION OF INDEPENDENCE IN MULTI-VERSION PROGRAMMING (the title carries an asterisk pointing to a funding footnote)
Authors (in the order printed): John C. Knight (Department of Computer Science, University of Virginia, Charlottesville, Virginia, 22903); Nancy G. Leveson (Department of Computer Science, University of California, Irvine, California, 92717)
Venue / identifier / version / date, as printed: none printed. The copy is an authors' manuscript: no journal name, no volume or issue, no submission or acceptance date, no "draft" or "submitted to" line, no IEEE masthead. The only dating evidence is internal: the funding footnote (NASA grant number NAG1-242 and a MICRO grant cofunded by the state of California and Hughes Aircraft Company), the statement that the tests ran "between May and September of 1984", and a reference list whose latest items are a NASA Technical Memorandum of January 1985 (ref. 7) and an M.S. thesis of May 1985 (ref. 17). So it was written after May 1985. Acknowledgements (p. 21-22) say the grant is cofunded by "the University of California" where the title-page footnote says "the state of California".
Pages in the copy: 46 (page 1 title and abstract; text pages numbered -1- to -22-; appendix with the requirements specification to -43-; references -44- to -46-). Double-spaced manuscript layout.
Differs from the citation in SOURCE or in my instructions: no difference in title or authors. The citation (IEEE Trans. Softw. Eng. SE-12(1):96-109, 1986) is not confirmed by anything on the copy, since the copy prints no venue or date; it is a manuscript, not the typeset article, as the instructions say, so pagination and possibly wording differ from the published version. The text layer uses ligature characters (fi, fl) and curly quotes; quotations below avoid ligature words.

## Coverage
Lines of paper.txt read, in order: 1-500, 501-1100, 1101-2144 (the last line).
Skimmed and not read closely: the appendix (the Launch Interceptor requirements specification, pp. 24-43: declarations, the fifteen conditions, worked examples of the matrices, glossary) was read for what it is but not checked for technical detail; the reference list (pp. 44-46) was skimmed. Tables 1, 3 and 4 appear in the text layer as one value per line, so I did not reconstruct them; I used the numbers the prose states.

## Summary
Knight and Leveson test the assumption, on which N-version programming's reliability claim rests, that independently written programs fail independently. Twenty-seven Pascal programs were written by students at two universities from one requirements specification (a "launch interceptor" decision), each passed a 200-case acceptance test, and all were then run on one million random test cases and compared against a "gold" program. Individual programs were very reliable, but tests on which several failed together were far more frequent than the independence model predicts; the model is rejected at the 99% level (z = 100.51). Roughly half the faults found were shared by two or more programs. The authors limit the result to this one problem and say it does not show N-version programming is useless.

## Main results
1. Design: twenty-seven versions (nine from UVA, eighteen from UCI) written by graduate and senior students from a single requirements specification, in Pascal, with a specified compiler; one gold program as oracle; one million randomly generated test cases.
QUOTE (p. 6): "students were asked to write programs from a …"
QUOTE (p. 6): "The result was a total of twenty seven …"
QUOTE (p. 19): "all of the versions were written by graduate …"
2. Separation: the students were told to be independent and not to talk to each other, but reference sources were unrestricted; questions went by electronic mail and general answers were broadcast; no development methodology was imposed.
QUOTE (p. 7): "students were carefully instructed not to discuss the …"
QUOTE (p. 7): "these few questions were submitted and answered by …"
QUOTE (p. 7): "No overall software development methodology was imposed on …"
3. Acceptance test: each program had fifteen debugging data sets and then a 200-case random acceptance test, a different set per program, before it entered the collection.
QUOTE (p. 8): "The acceptance test was a set of two …"
4. Scoring: correctness judged against the gold program, a Pascal rewrite of a FORTRAN program from the earlier RTI experiment, run on several million cases there.
QUOTE (p. 8): "All twenty seven programs were executed on these …"
QUOTE (p. 9): "A total of one million tests were run …"
QUOTE (p. 9): "Naturally, it is possible (but very unlikely) that …"
5. How failures were counted: a failure of a version on a test case is any discrepancy among 241 outputs, or an exception.
QUOTE (p. 11): "We record failure for a particular version on …"
6. Individual reliability was high: six versions had no failures; the rest succeeded on more than 99% of tests; twenty-three of twenty-seven on more than 99.9%.
QUOTE (p. 11): "Of the twenty seven, no failures were recorded …"
7. Coincident failures: Table 2 (p. 11) gives the number of test cases on which more than one version failed: 551 with two, 343 with three, 242 with four, 73 with five, 32 with six, 12 with seven, 2 with eight; these sum to 1255, the K used in the test. Test cases occurred on which eight of the twenty-seven versions failed.
QUOTE (p. 11): "Table 2 shows the number of test cases …"
8. Not a one-school effect: every pair of versions that failed together was one UVA and one UCI version; no common failures within a school were found in the preliminary analysis.
QUOTE (p. 11): "However, the exact opposite has been found."
QUOTE (p. 13): "In the preliminary analysis of common faults, all …"
9. The statistical test of independence. Null hypothesis: the independence model is correct. Model: each version has a constant per-test failure probability p_i (estimated from Table 1); under independence, P_more = 1 - P0 - P1 is the probability that two or more versions fail on a test; K, the count of such tests among n, is binomial; with n large a normal approximation gives a z statistic. With N = 27, n = 1,000,000 and K = 1255, z = 100.51, against 2.33, the 99% point; the null hypothesis is rejected "with a confidence level of 99%" and the authors reject independence of failures.
QUOTE (p. 13): "Separate versions of a program may fail on …"
QUOTE (p. 14): "For any given program, we assume that the …"
QUOTE (p. 14): "Under the hypothesis of independent failures, the quantity …"
QUOTE (p. 15): "has a distribution that is closely approximated by …"
QUOTE (p. 15): "the number of tests in which more than …"
QUOTE (p. 15): "However, clearly the only potential problem with the …"
QUOTE (p. 14): "from an operational viewpoint, it does not matter …"
10. Faults: forty-five faults (counted per instance of program text, so the same mistake in two similar conditions counts twice) were found; some unique to a version, some shared. Two shared faults are described: assuming that comparing cosines of angles is equivalent to comparing angles (four of 27 versions made it), and omitting the 180-degree case when testing three points for collinearity. The same fault gave different failure counts in different versions (231 and 37 in the collinearity case; whenever the second failed, the first did too).
QUOTE (p. 16): "Many of the faults were unique to individual …"
QUOTE (p. 21): "we have found that approximately one half of …"
11. Interpretation offered for the common faults (hypotheses, not tested here): parts of a problem are inherently harder; unique faults are those most likely to be caught by a compiler or testing; a flaw in the specification, which they do not believe happened.
QUOTE (p. 21): "Another possible hypothesis is that unique (random) faults …"
QUOTE (p. 22): "particular common faults made in this experiment are …"
12. What the authors say the result does and does not show (their own limits).
QUOTE (p. 20): "For the particular problem that was programmed for …"
QUOTE (p. 21): "First, it is conditional on the application that …"
QUOTE (p. 21): "A second point is that our result does …"
QUOTE (p. 21): "It means that the reliability of an N-version …"
QUOTE (p. 22): "then relying on random chance to get diversity …"
13. Stated limits of the experiment: small programs (327 to 1004 lines), so results bear only on duplication of small pieces; student subjects, defended as graduate or high-grade senior students, most with under a year of outside experience; the most experienced real-time programmer's version also contained faults shared with other versions; one million tests equated by the authors to about twenty years of operational use under stated assumptions.
QUOTE (p. 19): "The twenty seven versions ranged in length from …"
QUOTE (p. 19): "Of the twenty seven programmers, twenty one had …"
QUOTE (p. 20): "interconnection between components in a large modular system, …"
QUOTE (p. 20): "If the program is executed once per second …"
14. Intent of the design: the independence test was the primary goal.
QUOTE (p. 5): "A statistically rigorous test of independence was the …"

## Axes

### A1 Record
NOT ADDRESSED. The paper is about multi-version software, not an agent system. The only logs are the programmers' self-kept work logs and the test driver's failure counts, which are data, not a record that governs anything.
SEARCH: log | append | audit | signed | hash | record | ledger → 20 hits for "log" (work logs, "logical", "logic"), 2 "append" (the appendix), 0 audit, 1 "signed" (inside another word), 0 hash, a few "record" (the experimenters recording failures, "record holding parameters"); none is a tamper-evident log or a source of rules.

### A2 Who writes the rules, and when
NOT ADDRESSED. The nearest thing is that the experimenters wrote the requirements specification before the programmers began and the programmers could not change it; this is a specification for programs, not rules governing agents, and the paper says nothing about who may amend it beyond clarifications broadcast by electronic mail.
SEARCH: rule | law | charter | govern | amend | constitution → 0 hits for rule, law, charter, amend, constitution; "govern" 0. Hits for "specification" are the programming requirements document.

### A3 The acceptance or promotion test
PARTLY. A version enters the collection only after passing a 200-case random acceptance test (a different set per program); this is a fixed-size pass/fail gate, not a sequential or anytime-valid test, with no error guarantee and no carry-over of evidence. The test the paper is about is a one-shot fixed-sample z-test of the independence model on K = 1255 of n = 1,000,000 tests, with rejection at the 99% level.
QUOTE (p. 8): "Once a program passed its acceptance test, it …"
QUOTE (p. 15): "so we reject the null hypothesis with a …"
SEARCH (for the sequential part, which is absent): sequential | martingale | e-value | e-process | anytime | optional stopping → 0 hits each.

### A4 What is tested
NO (as to the agent-system sense). What is tested is the programs' outputs and, above all, the assumption that their failures are statistically independent. Nothing is tested about a harness, the liveness of a process or a human operator.
QUOTE (p. 15): "For this experiment, our null hypothesis is that …"
SEARCH: liveness | operator | intervention | repair | harness → 0 liveness, 0 intervention, 0 harness; "operator" 1 and "repair" 1 are a boolean operator and an unrelated word.

### A5 The evaluator
PARTLY. The evaluator of every version is a single fixed gold program, whose own correctness is argued from earlier testing and a walkthrough; the authors say a common fault in all 28 would not affect their result and would only strengthen it. It does not change during the experiment and there is no procedure for changing it.
QUOTE (p. 8): "As part of the RTI experiment, the gold …"
QUOTE (p. 9): "A gold version was used so that a …"
SEARCH (for change of evaluator): replace | update | revis | re-estimate → one hit, "Revision 19.0" of a PRIME user guide in the specification's reference list; none concern changing the oracle.

### A6 The human
NOT ADDRESSED. Humans are the subjects (programmers) and the experimenters; their acts are not logged for any governance purpose, counted as cost, or priced. The programmers' self-reported effort hours and their own reliability estimates are reported as background.
SEARCH: owner | approve | veto | oversight | intervention | override → 0 hits each. "human" 2 hits ("human lives", "human misconceptions"): not about a human in a control role.

### A7 Pre-registration
NOT ADDRESSED. The paper says the independence test was the design goal, and that the programmers' reliability estimates and questionnaires were gathered during the work, but it does not say the null hypothesis, model or acceptance criteria were written down and sealed before the results were seen.
SEARCH: pre-regist | preregist | register | prior to | in advance | sealed → 0 for pre-regist and sealed; "prior to testing" occurs once (p. 14, "prior to testing we had no knowledge of …"), which is about assuming equal failure probability per test case, not about registering criteria.

### A8 Scored claims
NOT ADDRESSED. The programmers were asked to estimate their program's reliability and the authors remark that most programs were more reliable than the estimates, but the estimates are reported, not scored by any rule, and carried no stake.
SEARCH: forecast | scoring | log loss | brier | stake | bet | calibrat → 0 forecast, 0 scoring, 0 brier, 0 calibrat; "stake" 2 hits are inside "mistake"; "bet" hits are "between". The estimates are the passage on p. 10 beginning "The programmers were asked also to estimate the …"

### A9 Independent or diverse checking
YES. This is the paper's subject. It measures whether errors of independently developed versions are independent and finds they are not, on this problem: shared faults, up to eight of twenty-seven versions failing on one input, and about half of the faults involving two or more programs. Diversity in the programmers' backgrounds and the two universities is argued, not engineered, and the authors say that relying on chance for diversity may not be effective.
QUOTE (p. 3): "It is assumed in the analysis of the …"
QUOTE (p. 11): "We record failure for a particular version on …"
QUOTE (p. 15): "Thus, we reject this assumption."
QUOTE (p. 19): "However, the use of two geographically separate universities …"
QUOTE (p. 22): "then relying on random chance to get diversity …"

### A10 What was evaluated
YES. Twenty-seven student-written Pascal versions of one 15-condition launch decision, each run on one million randomly generated test cases (May to September 1984, on fifteen machines at UVA and NASA Langley), checked against one gold program; per-version failure counts, the multiple-failure counts and the 45 faults are reported, including the negative result for the independence assumption and individual versions with large failure counts (for example version 22 with 9656 failures). Only one problem was used, and the authors say so.
QUOTE (p. 9): "A total of one million tests were run …"
QUOTE (p. 11): "Twenty three of the twenty seven were successful …"
QUOTE (p. 21): "First, it is conditional on the application that …"

## Closest to jack, and where it differs
My reading. Nearest is A9 and the diversity bullet in the jack summary: jack's second checker is written separately, in another language, by a session of a different model family, and the book is cautious about how much independence that buys. This paper is the classic empirical caution: independent development from one specification (here with an unrestricted shared pool of references) yielded versions whose failures coincided far more often than independence predicts, with shared faults arising from hard parts of the problem and from common misconceptions. It does not anticipate anything else in jack. Differences: the subjects are human students and the product is small programs, not model sessions or checkers; the comparison is to an oracle (the gold program), whereas jack compares two checkers with each other on every prefix, where a shared error would show no disagreement. The paper's own caveats (one problem, small programs) limit how far it carries.

## Anything odd
No text addressed to an AI reader. The copy prints no venue, date or "submitted to" line, so the IEEE citation cannot be confirmed from it. Small inconsistency: the funding footnote on page 1 says the MICRO grant was cofunded by "the state of California and Hughes Aircraft Company"; the acknowledgements say "the University of California". Table 3's cell values are in the text layer as one number per line; the table was not reconstructed. The text layer is clean, with ligature characters (fi, fl) and typographic quotes; one visible typo is quoted as printed ("the the", "more than version"). The text does not break off; the last page is references 16-18.
