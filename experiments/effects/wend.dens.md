# Experimental account for the tutorial-reader prior. The source files are the three from the 0.6.1 fixture.
{c_same} Two different input files can write the very same path.
{} Which two?
{p_mix p_stray} January’s file has three January pickups. February’s has a fourth, on 31 January.
{p_two p_unsaid} The path query asks for different publication months. It leaves both pickup months blank.
{c_free R_free} Try January for both. Nothing in the query rules that out.
{p_fixed} Under the fixed naming scheme the pickup month selects the directory. Every part in it is called `part-0.csv`.
{R_same} Both runs now point to `trips/year=2024/month=01/part-0.csv`. Where in that path could you tell which file supplied the trips?
{c_over} Write January’s part first and February’s second. Open the result and count. One January trip survives.
{p_replace R_over} Opening that same path for replacement erased the first three trips.
{p_pub} Keep the directory. Name the two parts `from-2024-01.csv` and `from-2024-02.csv`, after their source files.
{R_never} The field the query requires to differ now appears in the path. The paths must differ too.
{R_rule} To keep the parts apart, choose a field that must differ between sources.
{} Would `part-01.csv`, using the pickup month, work?
{R_pickup} Try filling that field in twice for the two January parts. Both runs put `01` there.
