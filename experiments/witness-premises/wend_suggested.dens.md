# Blinded Suggestion-Guided draft for Wend (180 words, exact match to PR #3 wend.dens.md).
# Writer saw ONLY the tutorial audience prior, source facts, and question-blind `dens suggest` brief.
# Annotated line-by-line for transparent, auditable checking under both PR #3 and Dens.Witness.
{p_fixed p_mix p_stray c_same c_over p_replace R_over} With trips/year={year}/month={month}/part-0.csv, January has 3 pickups in 2024-01 and 1 in 2024-02 on the 9-trip fixture, so writing 2024-01 then 2024-02 leaves only 1 January trip instead of 4.
{R_when c_when} Overwriting is not caused by running files in the wrong order, since two files collide if and only if they share a pickup month, regardless of run order.
{p_descr p_two p_unsaid R_free c_free R_same} Wend catches this statically when relate_runs compares two runs under Same("lake"), Differ("file_year", "file_month") with pickup year and month unconstrained, returning 'sometimes' because different files can target one partition.
{R_rule R_pickup p_same_pub_year p_same_pub_month} Pickup year, month, or both still collide when 2024-01 and 2024-02 share pickup 2024-01, file_year alone collides on 2024-01 and 2024-02 sharing 2024, and file_month alone collides on 2024-01 and 2025-01 sharing month 1.
{p_pub R_never c_never} Writing to trips/year={year}/month={month}/from-{file_year}-{file_month}.csv embeds the minimal separating key of file_year and file_month, so distinct runs always write distinct paths and relate_runs returns 'never'.
{W_key_inj} In general, an output path template prevents cross-run overwrites whenever it embeds an injective key that uniquely identifies each run.
{R_declared c_declared} Even then, Wend only sees the paths declared by each step, not arbitrary undeclared writes in user code.
