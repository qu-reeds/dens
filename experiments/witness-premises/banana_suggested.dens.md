# Blinded Suggestion-Guided draft for Banana / mibz2-post9 (120 words).
# Writer saw ONLY the audience prior, source facts, and question-blind `dens suggest` brief.
# Annotated line-by-line for transparent, auditable checking under both PR #3 and Dens.Witness.
{c_term c_word c_any c_first} A first-return word, from symbolic dynamics, is the bytes the ordinary walk writes from a kept row until first hitting any kept row, not necessarily itself.
{c_entry c_code c_share R_dict} Each kept row stores the next kept row index and a dictionary code, since rows share words.
{c_row_table W_fd_banana R_need_next_from_wit} Words do not determine destinations: rows 13 and 14 both emit "a banana," yet jump to 1 and 2, so destinations stay per row, not in the dictionary.
{c_hop R_hop R_layout_from_wit} Whole-word hops come from each entry covering that full walk, not packing; two separate u32 arrays yield identical words, destinations, and steps per row.
{c_pack c_small R_small c_fit R_fit R_why c_load R_why2} Packing into one 32-bit integer only cuts entries from 8 to 4 bytes, keeping more in cache and fetching both halves in one memory read.
