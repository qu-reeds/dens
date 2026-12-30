# Blinded Ordinary LLM draft for Wend (180 words, exact match to PR #3 wend.dens.md).
# Writer saw ONLY the tutorial audience prior and source facts; zero questions or suggestions.
# Annotated line-by-line for transparent, auditable checking under both PR #3 and Dens.Witness.
{p_fixed c_same R_when c_when} When each split output goes to trips/year={year}/month={month}/part-0.csv, two different monthly files can target the exact same path whenever they share a pickup month.
{p_mix p_stray c_over p_replace R_over} On the 9-trip fixture, January has 3 pickups in 2024-01 and 1 in 2024-02 for 4 total, so writing 2024-01 then 2024-02 with part-0.csv overwrites the earlier file and leaves only 1 January trip.
{p_descr p_two p_unsaid} Wend catches this bug before running code when relate_runs compares two runs constrained by Same("lake"), Differ("file_year", "file_month") while leaving pickup year and month unconstrained.
{R_free c_free R_same} Because the two runs can still share the same year and month values, both can resolve to identical part-0.csv paths, so relate_runs returns 'sometimes'.
{p_pub} The revised version fixes this by writing to trips/year={year}/month={month}/from-{file_year}-{file_month}.csv instead.
{R_never} Now the output filename embeds file_year and file_month, the exact inputs that Differ("file_year", "file_month") forces to differ across the two runs.
{c_never} Even when both runs write into the same pickup year and month directory, their filenames cannot match, so relate_runs confirms they never collide and returns 'never'.
{R_declared c_declared} Remember that Wend only sees the paths declared by each step, not arbitrary undeclared writes in user code.
