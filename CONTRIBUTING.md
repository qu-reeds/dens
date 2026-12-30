# Contributing to dens

How work gets from a question to `master`. The short rules are in [AGENTS.md](AGENTS.md).

## Set up

```bash
git config user.name "Louis Maddox"
git config user.email louismmx@gmail.com
python -m pip install -e '.[test]'
python -m pytest
```

Set the identity in this clone only. A contribution from someone else's fork keeps its own human author.

## Branches

| Work | Branch | How it lands |
|---|---|---|
| A line of research | `research/<question>` | a merge commit, which keeps its checkpoints |
| A fix, a page or tooling | `docs/<topic>`, `fix/<topic>` or similar | a squash, with a title and message written for it |
| A journal entry alone | none needed | an ordinary commit to `master`, after the local check |

Give each investigation its own branch. If two disagree, keep both and let a journal entry compare them. A branch that ends in a
negative result still lands its record. Never force-push or delete a branch that holds the only copy of something.

## Journal

The [journal](journal/README.md) is the dated research record. Finished essays are not journal entries.

- **One file per entry:** `journal/YYYY-MM-DD-topic.md`, or a folder of that name when it has attachments. Add it to the index.
- **Open with** the date, the status (conjecture, exploratory, confirmed, refuted, superseded) and the entry it follows.
- **Say what was believed, what the evidence was and what changed.** Mark each claim as from a source (cited exactly), measured
  here (with the command and commit) or conjectured.
- **Keep negative results,** and say what would reopen the question.
- **Don't rewrite an old entry's conclusions.** Add a new entry and link the two. Fixing a typo or a dead link is fine.

### Provenance

Research provenance says where an idea, annotation or reading came from. Git authorship says who is responsible for the
repository. Keep them apart.

- Name the model, and what it had seen, wherever that bears on the result. Annotators and experimental readers always count.
- File a chatbot's analysis only when Louis asks. Use a dated folder with `NN-response-verbatim.md`, the words unchanged, an
  *Origin* line giving the source and time, and a `README.md` saying what was asked, what is omitted and what not to rely on.
  [The explanatory-effects reviews](journal/2026-12-30-explanatory-effects-review/README.md) are the model to follow.
- Don't name a model in a commit message or pull request unless the change is about that provenance.

## Experiments

Exploratory work needs no contract. Label it exploratory, and don't report it as a test. A confirmatory claim needs one.

1. Copy [experiments/CONTRACT-TEMPLATE.md](experiments/CONTRACT-TEMPLATE.md) to `experiments/<name>/CONTRACT.md` and fill it in.
   It is the first file in that folder: shared materials and scripts that already exist stay where they are.
2. **Commit that file alone and push it, before any data it judges exists.** Its commit is the evidence that it came first.
3. Run the experiment. Cite the contract's commit beside the results, and report every outcome it named.
4. **Never edit the contract.** Record a departure in `AMENDMENTS.md` beside it, dated, with what had been seen by then. Results
   that depend on an amendment are exploratory.

[check_contracts.py](experiments/check_contracts.py) reads this from the history. The contract must be the first file in its
folder, committed alone and never changed, not even for a while. It can't see data kept elsewhere, or who had looked. A contract
that breaks the rule can't be repaired, so list it with the reason in `experiments/contract-exceptions.json` and call the
experiment exploratory. Land a contract with a merge commit, since a squash erases the order. [The pilot's predictions](docs/PREREGISTRATION.md) were
committed together with later work, so Git can't show they came first. This procedure fixes that.

## Protected text

Documentary narration, subtitles, transcripts, packets that contain them and private annotations live only in the private corpus.
Annotate there and publish the text-free half with `dens publish` ([how](docs/EXTENDING.md#subtitles-and-protected-text)). With the
corpus checked out beside this repository, run this before every push that touches those cases, the site or a finding about them:

```bash
python3 corpus/check_leaks.py --corpus ../dens-corpus --range origin/master..HEAD          # add `site` after a site build
```

CI runs it on every push to any branch, and again on the built site before anything is published. It reads whole files, across
line breaks and markup, and every version and message the commits add. It names the file and never the words. To see them, add
`--show`, and never paste that in public. **It fails closed:** with the corpus missing, incomplete or altered, nothing passes and
the site isn't published. So does adding a source to the corpus without listing it in `corpus/manifest.json`. A pull request from a
fork can't read the corpus, so a maintainer brings it onto a branch here.

It finds shared runs of six words, and any text of its own in a protected case. It can't see a paraphrase, a picture or a pull
request's description, so read those yourself. A coincidence goes in `corpus/leak-allow.json`, with its file, after someone has looked at it.
CI reads the corpus with a read-only deploy key, the `DENS_CORPUS_KEY` secret. Anyone who can push here can use it, so give push
access only to people who may read the corpus. If protected text reaches a public branch, tell Louis at once. Deleting it in a later commit doesn't remove it.

## Review

A pull request that changes the instrument, a formal claim, a finding, a contract or a check gets an independent review.
Corrections to prose don't need one.

- **Independent** means someone, or a fresh session, that didn't write the change and isn't told what the author expects.
- **Exact head.** The review names the full commit it read. A later push makes it stale for whatever that push changed.
- **Reproduce, don't just read.** Run the commands the pull request gives, and list what was not run.
- **Findings first,** each with a location and a consequence. Separate errors from disagreements of interpretation. The second
  kind is recorded, not forced to consensus.
- One round, then corrections, then a decision. The author answers each finding in the pull request.

## Integration

1. Merge `master` into the branch, then run `python -m pytest` and the local attribution check:

   ```bash
   python3 .github/attribution/check.py range origin/master..HEAD
   ```

2. Open the pull request. Say what can now be inferred or edited that couldn't before, how to reproduce it and what it doesn't
   establish. Leave out any footer your tool wants to add.
3. Wait for the checks and the review **at the head you will merge**. A red check holds the merge, and so does a missing
   `attribution` or `leakage` check. The others start only when a change touches what they read (below).
4. Merge that exact commit, with a message you wrote. Never let GitHub compose a squash message from the commits. No check sees
   the message before it lands, so test it first: `python3 .github/attribution/check.py message < message.txt`

   ```bash
   gh api -X PUT repos/qu-reeds/dens/pulls/N/merge -f sha=FULL_HEAD_SHA -f merge_method=squash \
     -f commit_title='…' -f commit_message='…'
   ```

5. Look at the checks on `master` afterwards.

Push when there is something to check, since every push runs CI. Re-run a failed job rather than pushing an empty commit.

| Check | What it runs | When |
|---|---|---|
| [Attribution](.github/workflows/attribution.yml) | identities, trailers and footers | always |
| [Leakage](.github/workflows/leakage.yml) | protected text in files, versions and messages | always |
| [Checks](.github/workflows/checks.yml) | contracts and the whole of `tests/`. Where `formal/` exists: the Lean build with no warnings, its axiom audit, the comparison with Python and the generated files | code, cases, experiments, proofs or tests change |
| [Documentation site](.github/workflows/site.yml) | the strict build, links and walkthrough, protected text in the result, then a preview | what the site is built from changes |

A branch that conflicts with `master` gets no run of its own. Ask for one at any commit, and link it in the pull request, since GitHub
won't show it there:

```bash
gh api -X POST repos/qu-reeds/dens/actions/workflows/checks.yml/dispatches -f ref=master -f 'inputs[ref]=FULL_SHA'
```

## The attribution check

[check.py](.github/attribution/check.py) runs on every pull request, including edits to its title or body, and on every push to
`master`. It reads:

- **commits:** author, committer and message, for everything the branch adds. The repository's own branches need the identity
  above, or GitHub's version of it on a merge. On a fork, and on `master` afterwards, only an AI tool's identity is refused;
- **the pull request's live title and body.** A footer that a tool appended to the end of the body is removed first. Attribution
  anywhere else in it fails, and a title is never edited;
- **files at that commit,** for trailers and whole-line tool footers. Prose, bylines and tables that name a model pass. Files
  under `journal/` with `verbatim` in their name are not scanned.

Anything it can't read is a failure. `[skip ci]` is refused where the check runs at all. On the newest commit GitHub starts no
run, which leaves the check missing.

**Its limits.** It reports a violation pushed straight to `master` but can't prevent it, so run the local check first. It doesn't
judge history from before it was added: five commits there carry an AI identity, and they stay, because published history
isn't rewritten. A pull request runs its own copy of the check, so review any change to it closely.
