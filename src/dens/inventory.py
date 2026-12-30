"""Closed vocabularies. D uses eRST/GUM labels unchanged; everything else is this project's own layer."""

# --- D: the published eRST inventory (GUM v11 labels). Do not extend it here. ---------------
NUCLEAR = """adversative-antithesis adversative-concession attribution-negative attribution-positive
causal-cause causal-result context-background context-circumstance contingency-condition
elaboration-additional elaboration-attribute evaluation-comment explanation-evidence
explanation-justify explanation-motivation mode-manner mode-means organization-heading
organization-phatic organization-preparation purpose-attribute purpose-goal restatement-partial
topic-question topic-solutionhood""".split()
MULTINUC = """adversative-contrast joint-disjunction joint-list joint-other joint-sequence
restatement-repetition same-unit""".split()
RELATIONS = set(NUCLEAR) | set(MULTINUC)

SIGNALS = {
    "dm": {"dm"},
    "orphan": {"orphan"},
    "graphical": {"colon", "dash", "items_in_sequence", "layout", "parentheses", "question_mark",
                  "quotation_marks", "semicolon"},
    "lexical": {"alternate_expression", "indicative_phrase", "indicative_word"},
    "morphological": {"mood", "tense"},
    "numerical": {"same_count"},
    "reference": {"comparative_reference", "demonstrative_reference", "personal_reference",
                  "propositional_reference"},
    "semantic": {"antonymy", "attribution_source", "lexical_chain", "meronymy", "negation",
                 "repetition", "synonymy"},
    "syntactic": {"causal_excess", "infinitival_clause", "interrupted_matrix_clause", "modified_head",
                  "nominal_modifier", "parallel_syntactic_construction", "past_participial_clause",
                  "present_participial_clause", "relative_clause", "reported_speech",
                  "subject_auxiliary_inversion"},
}
# eRST licenses a secondary edge with an orphan DM or an unambiguous morphosyntactic trigger only
# (Zeldes et al. 2025, 3.2). Everything else is refused, not quietly allowed.
SECONDARY_LICENCES = {("orphan", "orphan"), ("syntactic", "reported_speech"),
                      ("syntactic", "relative_clause"), ("syntactic", "infinitival_clause"),
                      ("syntactic", "present_participial_clause"),
                      ("syntactic", "past_participial_clause"), ("syntactic", "nominal_modifier")}

# --- U: relations in the world or the program. None of these is an eRST label. ----------------
U_TYPES = {
    "entails": "the premises jointly imply the conclusion",
    "evidences": "the premises bear on whether the conclusion is so",
    "causes": "a process produces or changes a state",
    "mechanism": "organised parts and activities jointly produce a capacity",
    "history": "a trait or design is understood through what preceded it",
    "constrains": "a task or contract requires something first",
    "enables": "a capability makes an outcome possible under conditions",
    "motivates": "a design or action was chosen for a goal",
    "counterfactual": "a stated change would change the outcome",
    "contrasts": "two cases differ in the respect named",
    "cooccurs": "observed together; no dependency claimed",
}
# Following one of these can answer a "why" or "how". The other types cannot explain on their own.
EXPLANATORY = {"entails", "causes", "mechanism", "history", "constrains", "enables", "motivates"}

# Ordered from strongest to weakest. A derivation is as good as its weakest link.
STATUS = ["verified", "supported", "modelled", "conditional", "hypothesis", "unsupported", "contradicted"]
RANK = {s: i for i, s in enumerate(STATUS)}
WARRANTED = "conditional"          # default threshold: this or better counts as warranted
NEEDS_EVIDENCE = {"verified", "supported", "modelled", "conditional", "contradicted"}

# --- M ------------------------------------------------------------------------------------------
ACTS = {
    "states": "the text says it",
    "implies": "the declared audience can recover it here without a new premise",
    "exhibits": "a table, code sample, output or shot shows it",
    "asks": "the text raises it as a question",
    "omits": "relevant to a declared question and never made available",
}
DISCLOSING = {"states", "implies", "exhibits"}     # the charitable reading
STRICT = {"states", "exhibits"}                    # credits nothing the reader must recover unaided
VERDICTS = ["warranted", "conditional", "mistyped", "unsupported", "contradicted", "organisational",
            "indeterminate"]

# What an eRST relation *presents* as holding in the world. This is the correspondence principle: it says
# which U relation would have to exist for the discourse relation to be more than rhetoric. Relations absent
# from this table organise the text and make no claim about U.
#
# Causal labels cover reasons for acting as well as physical causes, as they do in GUM ("I was cold, so I
# went in"), so they accept motives and histories. Anything that lets a reader
# go forward from premises to conclusion is grounds for believing the conclusion. What stays out: a mere
# co-occurrence or contrast presented as a cause, and a sign (`evidences`) presented as one.
_FORWARD = {"causes", "mechanism", "entails", "constrains"}
_CAUSAL = _FORWARD | {"enables", "motivates", "history"}
PRESENTS = {
    "causal-cause": _CAUSAL,
    "causal-result": _CAUSAL,
    "explanation-evidence": _FORWARD | {"evidences"},
    "explanation-justify": _CAUSAL | {"evidences"},
    "explanation-motivation": {"motivates", "enables", "constrains"},
    "purpose-goal": {"motivates", "enables"},
    "purpose-attribute": {"motivates", "enables"},
    "mode-means": {"mechanism", "enables", "causes"},
    "contingency-condition": _FORWARD | {"enables", "counterfactual"},
    "topic-solutionhood": _CAUSAL,
    "adversative-contrast": {"contrasts", "counterfactual"},
    "adversative-antithesis": {"contrasts", "counterfactual"},
}
INFERENTIAL = {r for r in PRESENTS if not r.startswith("adversative")}


def family(label):
    return "same-unit" if label.startswith("same-unit") else label.split("-")[0]
