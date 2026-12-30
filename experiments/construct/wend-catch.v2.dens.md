# Second version of wend-catch.dens.md, revised from what a mapper who couldn't see the tags found only implied.
# Everything after "Now list the whole job" is the original, except where a tag line says otherwise.
{} ## Catch the overwriting
{} Fill in both names for a part that goes in January's directory, once from January's file and once from February's:
```{p_fixed p_pub}
>>> january = {"lake": "data", "year": 2024, "month": 1}
>>> for file_month in 1, 2:
...     names = {**january, "file_year": 2024, "file_month": file_month}
...     print(fixed_name.paths["out"].render(january), " ", partition.paths["out"].render(names))
data/trips/year=2024/month=01/part-0.csv   data/trips/year=2024/month=01/from-2024-01.csv
data/trips/year=2024/month=01/part-0.csv   data/trips/year=2024/month=01/from-2024-02.csv
```
{p_fixed} The fixed name says when the trips were picked up, and nothing about the file they came from.
{p_mix c_free} Two files can hold trips from the same pickup month,
{R_same c_same} so both can be given one path,
{R_over c_over} and the second part written there replaces the first.
{p_pub p_two} The other name also has the month the file was published for, which is different for every file.
{R_never c_never} So no two files can share a path.
{} [`relate_runs`][wend.relate_runs] works this out from the descriptions:
```{c_same c_never}
>>> from wend import Differ, Same, relate_runs
>>> two_files = Same("lake"), Differ("file_year", "file_month")
>>> relate_runs(fixed_name.paths["out"], fixed_name.paths["out"], *two_files).same
'sometimes'
>>> relate_runs(partition.paths["out"], partition.paths["out"], *two_files).same
'never'
```
{p_two} `two_files` says that both runs use one dataset and that their published months differ.
{p_unsaid R_free} It says nothing about the pickup month, so that may be the same or not,
{R_when c_when} and with the fixed name that settles it: the files share a path when they share a pickup month, and not otherwise.
{p_descr} The months are still blanks in these descriptions,
{R_all c_all} so `'never'` is about every month there could be, and not only our three.
{R_rule c_rule} Published months must differ and pickup months needn't, so only the published month can keep the names apart.
{R_pickup c_pickup} Call the parts `part-01.csv` after their pickup month, and two files with January trips would still write to one path.
{p_descr R_declared c_declared} wend compares what you described, so it won't notice if your code writes somewhere else.
{} ## Catch the early join
{} Now list the whole job:
{} three files to split, three months to join and three files to delete.
{} [`Step.bind`][wend.conditions.Step.bind] fills in the blanks that are known in advance, and an [`EffectGraph`][wend.effects.EffectGraph] compares every step's paths with every other's:
```
from wend.effects import EffectGraph


def plan(root, partition=partition):
    runs = {}
    for y, m in RAW:
        source = {"lake": root, "file_year": y, "file_month": m}
        runs[f"compact {y}-{m:02d}"] = compact.bind(lake=root, year=y, month=m)
        runs[f"purge {y}-{m:02d}"] = purge.bind(source)
        runs[f"partition {y}-{m:02d}"] = partition.bind(source)
    return EffectGraph(runs, shared=False, existing=[root])


graph = plan("planned")
```
{p_blank} `partition` still has `year` and `month` blank, and `shared=False` says that each run fills them in for itself: February's file can write to January while March's writes to February.
{c_root R_root c_nowait} `existing=[root]` says that the dataset's directory is there already, so no step has to wait for another to make it.
{} What does joining January have to wait for?
```{c_needs}
>>> needs = graph.dependencies()
>>> sorted(needs["compact 2024-01"])
['partition 2024-01', 'partition 2024-02', 'partition 2024-03']
```
{c_needs} All three files, not only January's.
{p_dir} `compact` reads January's *directory*,
{p_blank} each `partition` may write a file inside any month's directory,
{R_may c_may} and so any of the three may add to January.
{R_needs c_needs} The join would miss whatever came later, so it has to wait for all of them.
{R_march c_march} March's file is listed because it could hold January trips. This one doesn't, but wend goes by what a step may write and never opens the file.
{} Now hold your own plan against that.
{c_order R_tell c_tell} wend doesn't see the month-by-month loop unless you show it, so write down its order and ask which of the needed steps come too late:
```{c_late}
>>> loop = [
...     f"{kind} {y}-{m:02d}" for y, m in RAW for kind in ("partition", "compact", "purge")
... ]
>>> joined = loop.index("compact 2024-01")
>>> [step for step in loop[joined:] if step in needs["compact 2024-01"]]
['partition 2024-02', 'partition 2024-03']
```
{c_late} February's and March's files would be split after January is joined.
{R_early c_early} January's join needs both, so the loop runs it too early. That is the first mistake.
{p_stray R_miss c_miss} February's file has a January trip, which would arrive after January's output was written, so the output would be one trip short.
{} Nothing has run yet.
