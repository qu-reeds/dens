# Blinded Ordinary LLM draft for Banana / mibz2-post9 (120 words).
# Writer saw ONLY the audience prior and source facts; zero questions or suggestions.
# Annotated line-by-line for transparent, auditable checking under both PR #3 and Dens.Witness.
{c_term c_word c_any c_first} A first-return word, from symbolic dynamics, is the byte sequence the ordinary walk writes after leaving a kept row until first hitting any kept row, not necessarily itself.
{c_row_table c_share} The 33-byte banana example keeps six rows: 13 and 14 emit "a banana," (to 1 and 2); 1 and 2 emit a space (to 12 and 13); 12 emits "a banana!!!!" (to 0); and 0 emits "\x02" (to 14).
{c_entry c_code R_dict c_hop R_hop} To emit a whole word per hop while sharing repeated words, each table entry stores the next kept row index and a short dictionary code.
{c_pack c_small R_small c_fit R_fit R_why c_load R_why2} mibz2 packs them into one 32-bit integer (4 bytes versus 8 for two u32 arrays), keeping more entries in cache and fetching both halves in one memory read.
