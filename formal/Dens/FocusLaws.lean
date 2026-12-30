import Dens.Focus
import Dens.Examples

/-!
# Algebraic Laws, Capacity Monotonicity, Callbacks, and Soft Attachment Costs

1. Mattson-style inclusion monotonicity for LRU focus (`cap₁ ≤ cap₂`, `b₁ ≤ b₂`, `c₂ ≤ c₁`).
2. Counterexample: FIFO focus violates capacity monotonicity (Bélády-type anomaly).
3. Necessary & sufficient conditions for disclosure, repetition, and callbacks to change
   accessible derivations; failure of `xyx = xy` and multi-step `xx = x`.
4. eRST/SDRT attachment as a soft retrieval-cost modifier (kernel-sound, never a permanent
   hard gate) vs hard right-frontier gating (blocks valid derivations at all budgets) and
   discourse-edge shortcuts (unsound relative to `Model`).
5. Concrete witnesses on the `Taxi` (`wend-catch`), `Film` (`mibz2-post9`), and `Skate`
   (`bp3-e05-skate`) slices.
-/

namespace Dens

def unitCost : CostFn := fun _ => 1

/-! ### 1. Retrieval Cost Lemmas and Antitonicity -/

theorem foldl_add_shift {α} (f : α → Nat) (xs : List α) (a b : Nat) :
    xs.foldl (fun acc x => acc + f x) (a + b) = a + xs.foldl (fun acc x => acc + f x) b := by
  induction xs generalizing b with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.foldl]
    rw [Nat.add_assoc, ih (b + f x)]

theorem foldl_cost_le (c₁ c₂ : CostFn) (f₁ f₂ : List String) (xs : List String)
    (hsub : ∀ x ∈ f₁, x ∈ f₂) (hc : ∀ p, c₂ p ≤ c₁ p) (a₁ a₂ : Nat) (ha : a₂ ≤ a₁) :
    xs.foldl (fun acc p => if p ∈ f₂ then acc else acc + c₂ p) a₂ ≤
    xs.foldl (fun acc p => if p ∈ f₁ then acc else acc + c₁ p) a₁ := by
  induction xs generalizing a₁ a₂ with
  | nil => exact ha
  | cons x xs ih =>
    simp only [List.foldl]
    apply ih
    by_cases h1 : x ∈ f₁
    · have h2 : x ∈ f₂ := hsub x h1
      simp only [h1, h2, ↓reduceIte]
      exact ha
    · simp only [h1, ↓reduceIte]
      by_cases h2 : x ∈ f₂
      · simp only [h2, ↓reduceIte]; omega
      · simp only [h2, ↓reduceIte]; have := hc x; omega

theorem retrievalCost_antitone {c₁ c₂ : CostFn} {f₁ f₂ : List String} {r : Rule}
    (hsub : ∀ x ∈ f₁, x ∈ f₂) (hc : ∀ p, c₂ p ≤ c₁ p) :
    retrievalCost c₂ f₂ r ≤ retrievalCost c₁ f₁ r :=
  foldl_cost_le c₁ c₂ f₁ f₂ (reqFacts r) hsub hc 0 0 (Nat.le_refl 0)

theorem foldl_cost_subset_mono (costFn : CostFn) (f₁ f₂ : List String) (xs : List String)
    (h : ∀ x ∈ xs, x ∈ f₁ → x ∈ f₂) (a₁ a₂ : Nat) (ha : a₂ ≤ a₁) :
    xs.foldl (fun acc p => if p ∈ f₂ then acc else acc + costFn p) a₂ ≤
    xs.foldl (fun acc p => if p ∈ f₁ then acc else acc + costFn p) a₁ := by
  induction xs generalizing a₁ a₂ with
  | nil => exact ha
  | cons x xs ih =>
    simp only [List.foldl]
    apply ih (fun y hy => h y (List.mem_cons_of_mem x hy))
    by_cases h1 : x ∈ f₁
    · have h2 : x ∈ f₂ := h x (List.mem_cons_self ..) h1
      simp only [h1, h2, ↓reduceIte]
      exact ha
    · simp only [h1, ↓reduceIte]
      by_cases h2 : x ∈ f₂
      · simp only [h2, ↓reduceIte]; omega
      · simp only [h2, ↓reduceIte]; omega

/-! ### 2. Capacity Monotonicity for LRU Focus (Mattson Inclusion Property) -/

theorem erase_append_of_nodup {α} [BEq α] [LawfulBEq α] {xs ys : List α} {x : α}
    (hnd : (xs ++ ys).Nodup) :
    (xs ++ ys).erase x =
      if x ∈ xs then xs.erase x ++ ys else xs ++ ys.erase x := by
  induction xs with
  | nil => simp
  | cons a xs ih =>
    rw [List.cons_append, List.nodup_cons] at hnd
    by_cases hax : a == x
    · have hax' : a = x := eq_of_beq hax
      subst hax'
      simp [List.erase_cons_head]
    · rw [List.cons_append, List.erase_cons_tail hax]
      have hsub := ih hnd.2
      by_cases hmem : x ∈ xs
      · simp only [hmem, ↓reduceIte] at hsub
        have hmem' : x ∈ a :: xs := List.mem_cons_of_mem a hmem
        simp only [hmem', ↓reduceIte, List.erase_cons_tail hax, List.cons_append]
        rw [hsub]
      · have hne' : a ≠ x := fun he => hax (by simp [he])
        have hmem' : x ∉ a :: xs := by
          intro hm
          rcases List.mem_cons.mp hm with rfl | hm
          · exact hne' rfl
          · exact hmem hm
        simp only [hmem, ↓reduceIte] at hsub
        simp only [hmem', ↓reduceIte, List.cons_append]
        rw [hsub]

theorem prefix_take_mono {α} {xs ys : List α} {m n : Nat}
    (hp : xs <+: ys) (hmn : m ≤ n) : xs.take m <+: ys.take n := by
  obtain ⟨rest, rfl⟩ := hp
  induction xs generalizing m n with
  | nil => simp
  | cons a xs ih =>
    cases m with
    | zero => simp
    | succ m =>
      cases n with
      | zero => omega
      | succ n =>
        simp only [List.cons_append, List.take_succ_cons]
        have hrec := ih (by omega : m ≤ n)
        obtain ⟨r, hr⟩ := hrec
        exact ⟨r, by simp [hr]⟩

/-- LRU stack inclusion property: promoting any item preserves prefix order
    between duplicate-free focus lists whenever `cap₁ ≤ cap₂`. -/
theorem promote_prefix {cap₁ cap₂ : Nat} {x : String} {f₁ f₂ : List String}
    (hnd₂ : f₂.Nodup) (hp : f₁ <+: f₂) (hcap : cap₁ ≤ cap₂) :
    promote cap₁ x f₁ <+: promote cap₂ x f₂ := by
  obtain ⟨rest, rfl⟩ := hp
  unfold promote
  apply prefix_take_mono _ hcap
  rw [erase_append_of_nodup hnd₂]
  split
  · rename_i hx
    exact ⟨rest, by simp⟩
  · rename_i hx
    have h1 : f₁.erase x = f₁ := List.erase_of_not_mem hx
    rw [h1]
    exact ⟨rest.erase x, by simp⟩

theorem stepFocus_monotone {cap₁ cap₂ b₁ b₂ : Nat} {c₁ c₂ : CostFn} {u : Theory}
    {s₁ s₂ : FocusState} {a : FocusAct} {t₁ : FocusState}
    (hcap : cap₁ ≤ cap₂) (hb : b₁ ≤ b₂) (hc : ∀ p, c₂ p ≤ c₁ p)
    (hstore : s₁.store = s₂.store) (hpref : s₁.focus <+: s₂.focus)
    (hnd₂ : s₂.focus.Nodup)
    (hstep : stepFocus cap₁ b₁ c₁ u s₁ a = some t₁) :
    ∃ t₂, stepFocus cap₂ b₂ c₂ u s₂ a = some t₂ ∧
      t₁.store = t₂.store ∧ t₁.focus <+: t₂.focus ∧ t₂.focus.Nodup := by
  have hsub : ∀ x ∈ s₁.focus, x ∈ s₂.focus := fun _ hx => hpref.subset hx
  cases focusChecked.mp hstep with
  | @give p hp =>
    refine ⟨⟨{s₂.store with facts := add p s₂.store.facts}, promote cap₂ p s₂.focus⟩, ?_, ?_, ?_, ?_⟩
    · exact focusChecked.mpr (.give hp)
    · simp [hstore]
    · exact promote_prefix hnd₂ hpref hcap
    · exact promote_nodup hnd₂
  | @offer id ho =>
    refine ⟨⟨{s₂.store with offers := add id s₂.store.offers}, s₂.focus⟩, ?_, ?_, ?_, ?_⟩
    · exact focusChecked.mpr (.offer ho)
    · simp [hstore]
    · exact hpref
    · exact hnd₂
  | @recall p hp =>
    refine ⟨⟨s₂.store, promote cap₂ p s₂.focus⟩, ?_, ?_, ?_, ?_⟩
    · exact focusChecked.mpr (.recall (hstore ▸ hp))
    · exact hstore
    · exact promote_prefix hnd₂ hpref hcap
    · exact promote_nodup hnd₂
  | @use r hr ho ps mode hcost =>
    have hcost₂ : retrievalCost c₂ s₂.focus r ≤ b₂ :=
      Nat.le_trans (retrievalCost_antitone hsub hc) (Nat.le_trans hcost hb)
    refine ⟨⟨{s₂.store with facts := add r.conclusion s₂.store.facts, used := add r s₂.store.used},
             promote cap₂ r.conclusion s₂.focus⟩, ?_, ?_, ?_, ?_⟩
    · exact focusChecked.mpr (.use hr (hstore ▸ ho) (fun p hp => hstore ▸ ps p hp) (hstore ▸ mode) hcost₂)
    · simp [hstore]
    · exact promote_prefix hnd₂ hpref hcap
    · exact promote_nodup hnd₂

/-- Capacity, budget, and cost-function monotonicity for arbitrary LRU runs. -/
theorem runFocus_monotone {cap₁ cap₂ b₁ b₂ : Nat} {c₁ c₂ : CostFn} {u : Theory}
    {s₁ s₂ : FocusState} {xs : List FocusAct} {t₁ : FocusState}
    (hcap : cap₁ ≤ cap₂) (hb : b₁ ≤ b₂) (hc : ∀ p, c₂ p ≤ c₁ p)
    (hstore : s₁.store = s₂.store) (hpref : s₁.focus <+: s₂.focus)
    (hnd₂ : s₂.focus.Nodup)
    (hrun : runFocus cap₁ b₁ c₁ u s₁ xs = some t₁) :
    ∃ t₂, runFocus cap₂ b₂ c₂ u s₂ xs = some t₂ ∧
      t₁.store = t₂.store ∧ t₁.focus <+: t₂.focus := by
  induction xs generalizing s₁ s₂ with
  | nil =>
    simp [runFocus] at hrun
    subst t₁
    exact ⟨s₂, rfl, hstore, hpref⟩
  | cons a xs ih =>
    simp only [runFocus, Option.bind_eq_some] at hrun
    obtain ⟨m₁, ha, hxs⟩ := hrun
    obtain ⟨m₂, ha₂, hms, hmp, hmnd⟩ :=
      stepFocus_monotone hcap hb hc hstore hpref hnd₂ ha
    obtain ⟨t₂, ht₂, hts, htp⟩ := ih hms hmp hmnd hxs
    exact ⟨t₂, by simp [runFocus, ha₂, ht₂], hts, htp⟩

/-- Bounded multi-step derivations are monotone in focus set, budget, cost, and height. -/
theorem withinFocus_monotone {c₁ c₂ : CostFn} {b₁ b₂ n₁ n₂ : Nat} {u : Theory}
    {g o f₁ f₂ : List String} {p : String}
    (hsub : ∀ x ∈ f₁, x ∈ f₂) (hb : b₁ ≤ b₂) (hc : ∀ q, c₂ q ≤ c₁ q) (hn : n₁ ≤ n₂)
    (h : WithinFocus c₁ b₁ u g o f₁ n₁ p) :
    WithinFocus c₂ b₂ u g o f₂ n₂ p := by
  induction h generalizing n₂ with
  | base hg => exact .base hg
  | @derive m r ok ho k hcost _ ih =>
    cases n₂ with
    | zero => omega
    | succ k₂ =>
      have hcost₂ : retrievalCost c₂ f₂ r ≤ b₂ :=
        Nat.le_trans (retrievalCost_antitone hsub hc) (Nat.le_trans hcost hb)
      exact .derive ok ho k hcost₂ (fun x hx => ih x hx (by omega))

/-! ### 3. Failed Assumption: FIFO Focus Violates Capacity Monotonicity -/

/-- FIFO focus replacement without refresh-on-hit: if `x` is already in focus,
    its position is NOT refreshed; otherwise `x` enters at the front and evicts the tail. -/
def promoteFIFO (cap : Nat) (x : String) (f : List String) : List String :=
  if x ∈ f then f.take cap else (x :: f).take cap

def stepFIFO (cap budget : Nat) (costFn : CostFn) (u : Theory) (s : FocusState) :
    FocusAct → Option FocusState
  | .give p =>
    if u.admitFact p then
      some ⟨{s.store with facts := add p s.store.facts}, promoteFIFO cap p s.focus⟩
    else none
  | .offer id =>
    if u.rules.any (·.cert.id == id) then
      some ⟨{s.store with offers := add id s.store.offers}, s.focus⟩
    else none
  | .recall p =>
    if p ∈ s.store.facts then
      some ⟨s.store, promoteFIFO cap p s.focus⟩
    else none
  | .use r =>
    if ready u s.store r && decide (retrievalCost costFn s.focus r ≤ budget) then
      some ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
            promoteFIFO cap r.conclusion s.focus⟩
    else none

def runFIFO (cap budget : Nat) (costFn : CostFn) (u : Theory) (s : FocusState) :
    List FocusAct → Option FocusState
  | [] => some s
  | a :: xs => (stepFIFO cap budget costFn u s a).bind fun t =>
      runFIFO cap budget costFn u t xs

namespace Toy
private def cert (id : String) : Cert := ⟨id, .verified, ["ev"], []⟩
def rA : Rule := ⟨cert "R_a", .entails, ["a"], "z"⟩
def rAB : Rule := ⟨cert "R_ab", .entails, ["a", "b"], "z"⟩
def u : Theory :=
  ⟨[cert "a", cert "b", cert "c", cert "d", cert "z"], [rA, rAB], ["ev"], []⟩

/-- Concrete Bélády-type counterexample: under FIFO without refresh-on-hit,
    `[give a, give b, give c, recall a, give d, offer R_a, use R_a]` SUCCEEDS at
    capacity 2 (where `a` was evicted by `c` and re-inserted fresh by `recall a`)
    and FAILS at capacity 3 (where `recall a` was a no-op so `d` evicted `a`)! -/
theorem fifo_not_monotone :
    let xs : List FocusAct :=
      [.give "a", .give "b", .give "c", .recall "a", .give "d", .offer "R_a", .use rA]
    (runFIFO 2 0 unitCost u {} xs).isSome = true ∧
    runFIFO 3 0 unitCost u {} xs = none := by
  decide

/-- Under LRU, the exact same sequence succeeds at BOTH capacity 2 and capacity 3. -/
theorem lru_handles_fifo_counterexample :
    let xs : List FocusAct :=
      [.give "a", .give "b", .give "c", .recall "a", .give "d", .offer "R_a", .use rA]
    (runFocus 2 0 unitCost u {} xs).isSome = true ∧
    (runFocus 3 0 unitCost u {} xs).isSome = true := by
  decide

/-! ### 4. Failure of `xyx = xy` and Multi-Step `xx = x` -/

/-- `xyx = xy` fails in the focus-and-retrieval semantics (both at state level
    and at observable derivation level). -/
theorem leftRegular_fails :
    let x : List FocusAct := [.give "a"]
    let y : List FocusAct := [.give "b"]
    denoteFocus 1 0 unitCost u (x ++ y ++ x) ≠ denoteFocus 1 0 unitCost u (x ++ y) := by
  intro x y h
  have h1 : runFocus 1 0 unitCost u {} (x ++ y ++ x) =
      some ⟨{facts := ["b", "a"]}, ["a"]⟩ := by decide
  have h2 : runFocus 1 0 unitCost u {} (x ++ y) =
      some ⟨{facts := ["b", "a"]}, ["b"]⟩ := by decide
  have hd : denoteFocus 1 0 unitCost u (x ++ y ++ x) {} ⟨{facts := ["b", "a"]}, ["a"]⟩ :=
    focusAdequacy.mpr h1
  rw [h, focusAdequacy, h2] at hd
  have hne : (some ⟨{facts := ["b", "a"]}, ["b"]⟩ : Option FocusState) ≠
      some ⟨{facts := ["b", "a"]}, ["a"]⟩ := by decide
  exact hne hd

/-- Observational failure of `xyx = xy`: `x ++ y ++ z` fails to derive `rA`,
    whereas `x ++ y ++ x ++ z` (repetition) and `x ++ y ++ [.recall "a"] ++ z`
    (callback) both succeed with identical persistent store before `z`. -/
theorem leftRegular_derivation_fails :
    let x : List FocusAct := [.give "a"]
    let y : List FocusAct := [.give "b"]
    let z : List FocusAct := [.offer "R_a", .use rA]
    runFocus 1 0 unitCost u {} (x ++ y ++ z) = none ∧
    (runFocus 1 0 unitCost u {} (x ++ y ++ x ++ z)).isSome = true ∧
    (runFocus 1 0 unitCost u {} (x ++ y ++ [.recall "a"] ++ z)).isSome = true := by
  decide

/-- Even idempotence `xx = x` fails for multi-step passages that derive a fresh
    conclusion which evicts another required premise from bounded focus! -/
theorem idempotent_passage_fails :
    let s : FocusState := ⟨{facts := ["b"], offers := ["R_ab"]}, ["b"]⟩
    let x : List FocusAct := [.give "a", .use rAB]
    (runFocus 2 0 unitCost u s x).isSome = true ∧
    runFocus 2 0 unitCost u s (x ++ x) = none := by
  decide

theorem idempotent_denote_fails :
    let x : List FocusAct := [.give "a", .use rAB]
    denoteFocus 2 0 unitCost u (x ++ x) ≠ denoteFocus 2 0 unitCost u x := by
  intro x h
  let s : FocusState := ⟨{facts := ["b"], offers := ["R_ab"]}, ["b"]⟩
  have h1 : runFocus 2 0 unitCost u s x =
      some ⟨{facts := ["z", "a", "b"], offers := ["R_ab"], used := [rAB]}, ["z", "a"]⟩ := by decide
  have h2 : runFocus 2 0 unitCost u s (x ++ x) = none := by decide
  have hd : denoteFocus 2 0 unitCost u x s _ := focusAdequacy.mpr h1
  rw [← h, focusAdequacy, h2] at hd
  cases hd

/-- An irrelevant callback `recall "c"` on a full focus `[a, b]` (`cap = 2`)
    evicts `b` and BLOCKS `use rAB`, which succeeded without the callback! -/
theorem irrelevant_callback_can_harm :
    let s : FocusState := ⟨{facts := ["a", "b", "c"], offers := ["R_ab"]}, ["a", "b"]⟩
    (stepFocus 2 0 unitCost u s (.use rAB)).isSome = true ∧
    runFocus 2 0 unitCost u s [.recall "c", .use rAB] = none := by
  decide

end Toy

/-! ### 5. Exact Characterization of Disclosure, Repetition, and Callbacks -/

/-- A callback cannot fabricate ungrounded facts. -/
theorem recall_requires_grounding {cap budget costFn u s p}
    (h : p ∉ s.store.facts) :
    stepFocus cap budget costFn u s (.recall p) = none := by
  simp [stepFocus, h]

/-- A callback never alters persistent grounded knowledge. -/
theorem recall_preserves_store {cap budget costFn u s p t}
    (h : stepFocus cap budget costFn u s (.recall p) = some t) :
    t.store = s.store := by
  cases focusChecked.mp h
  rfl

/-- Repetition of an already-grounded fact has the exact same operational effect
    as an explicit callback. -/
theorem repetition_eq_recall {cap budget costFn u s p}
    (ha : u.admitFact p = true) (hmem : p ∈ s.store.facts) :
    stepFocus cap budget costFn u s (.give p) =
      stepFocus cap budget costFn u s (.recall p) := by
  simp [stepFocus, ha, hmem, add]

/-- Single `recall p` is still idempotent (`[recall p, recall p]` = `[recall p]`)
    when `cap > 0` and `focus` is duplicate-free. -/
theorem promote_idem {cap : Nat} {x : String} {f : List String} :
    promote cap x (promote cap x f) = promote cap x f := by
  unfold promote
  cases cap with
  | zero => rfl
  | succ k =>
    simp only [List.take_succ_cons, List.erase_cons_head, List.take_take, Nat.min_self]

theorem single_recall_idempotent {cap budget costFn u s p t}
    (h : stepFocus cap budget costFn u s (.recall p) = some t) :
    stepFocus cap budget costFn u t (.recall p) = some t := by
  cases focusChecked.mp h with
  | recall hp =>
    simp only [stepFocus, hp, ↓reduceIte, promote_idem]

theorem single_give_idempotent {cap budget costFn u s p t}
    (h : stepFocus cap budget costFn u s (.give p) = some t) :
    stepFocus cap budget costFn u t (.give p) = some t := by
  cases focusChecked.mp h with
  | give hp =>
    have hmem : p ∈ add p s.store.facts := mem_add.mpr (.inl rfl)
    have hadd : add p (add p s.store.facts) = add p s.store.facts := if_pos hmem
    simp only [stepFocus, hp, ↓reduceIte, hadd, promote_idem]

/-- An irrelevant callback `recall q` (`q ∉ reqFacts r`) can NEVER reduce the
    retrieval cost of rule `r` (it can only keep it equal or increase it by eviction). -/
theorem irrelevant_callback_no_cost_drop {cap : Nat} {costFn : CostFn}
    {f : List String} {r : Rule} {q : String}
    (hirr : q ∉ reqFacts r) :
    retrievalCost costFn f r ≤ retrievalCost costFn (promote cap q f) r := by
  unfold retrievalCost
  apply foldl_cost_subset_mono costFn (promote cap q f) f (reqFacts r) _ 0 0 (Nat.le_refl 0)
  intro x hx hmem
  rcases mem_promote_subset hmem with rfl | hold
  · exact False.elim (hirr hx)
  · exact hold

/-- Necessary condition for a callback/repetition `p` to unlock a previously
    inaccessible rule `r`: `p` MUST be a required fact of `r`, MUST have been
    out of focus, and MUST have strictly positive retrieval cost! -/
theorem recall_necessary_for_gain {cap budget : Nat} {costFn : CostFn}
    {f : List String} {r : Rule} {p : String}
    (hbefore : budget < retrievalCost costFn f r)
    (hafter : retrievalCost costFn (promote cap p f) r ≤ budget) :
    p ∈ reqFacts r ∧ p ∉ f ∧ 0 < costFn p := by
  have hmem_req : p ∈ reqFacts r := by
    apply Classical.byContradiction
    intro hnot
    have hle := irrelevant_callback_no_cost_drop (cap := cap) (costFn := costFn) (f := f) hnot
    omega
  have hnot_f : p ∉ f := by
    intro hpf
    have hsub : ∀ x ∈ promote cap p f, x ∈ f := by
      intro x hx
      rcases mem_promote_subset hx with rfl | hold
      · exact hpf
      · exact hold
    have hle := retrievalCost_antitone (c₁ := costFn) (c₂ := costFn) (r := r) hsub (fun _ => Nat.le_refl _)
    omega
  have hpos : 0 < costFn p := by
    apply Classical.byContradiction
    intro hzero
    have hz : costFn p = 0 := by omega
    have hle : retrievalCost costFn f r ≤ retrievalCost costFn (promote cap p f) r := by
      unfold retrievalCost
      suffices ∀ (xs : List String) (a₁ a₂ : Nat), a₁ ≤ a₂ →
          xs.foldl (fun acc x => if x ∈ f then acc else acc + costFn x) a₁ ≤
          xs.foldl (fun acc x => if x ∈ promote cap p f then acc else acc + costFn x) a₂ by
        exact this (reqFacts r) 0 0 (Nat.le_refl 0)
      intro xs
      induction xs with
      | nil => intro a₁ a₂ h; exact h
      | cons x xs ih =>
        intro a₁ a₂ h
        simp only [List.foldl]
        apply ih
        by_cases hxp : x = p
        · subst hxp
          simp only [hnot_f, ↓reduceIte, hz, Nat.add_zero]
          by_cases h2 : x ∈ promote cap x f
          · simp only [h2, ↓reduceIte]; exact h
          · simp only [h2, ↓reduceIte, hz, Nat.add_zero]; exact h
        · by_cases h2 : x ∈ promote cap p f
          · have h1 : x ∈ f := by
              rcases mem_promote_subset h2 with rfl | hold
              · exact False.elim (hxp rfl)
              · exact hold
            simp only [h1, h2, ↓reduceIte]; exact h
          · simp only [h2, ↓reduceIte]
            by_cases h1 : x ∈ f
            · simp only [h1, ↓reduceIte]; omega
            · simp only [h1, ↓reduceIte]; omega
    omega
  exact ⟨hmem_req, hnot_f, hpos⟩

/-! ### 6. eRST/SDRT Soft Retrieval Cost vs Unsound Hard Gate -/

/-- Attachment-informed soft retrieval cost: items on the eRST/SDRT right
    frontier (or linked by a secondary edge) cost `cRF`; off-frontier items
    cost `cOff`. Both are finite `Nat` values. -/
def attachCost (onFrontier : String → Bool) (cRF cOff : Nat) : CostFn :=
  fun p => if onFrontier p then cRF else cOff

/-- Soft attachment cost preserves kernel and truth soundness for ANY
    attachment predicate `onFrontier` (including differing annotator graphs). -/
theorem attachCost_sound {cap budget cRF cOff : Nat} {onFrontier : String → Bool}
    {u : Theory} {s : FocusState} {xs : List FocusAct} {t : FocusState} {m : Model u}
    (h : runFocus cap budget (attachCost onFrontier cRF cOff) u s xs = some t)
    (v : TrueAt m s.store) (honest : ∀ a ∈ xs, FocusHonest m a) :
    TrueAt m t.store :=
  focus_truth_sound h v honest

/-- For any single rule, its retrieval cost under any finite `costFn` is finite,
    so any kernel-valid trace `ks` succeeds under `runFocus` at a finite retrieval
    budget `B` — a soft cost function NEVER acts as a permanent hard gate! -/
def traceMaxCost (costFn : CostFn) : List Act → Nat
  | [] => 0
  | .use r :: xs => max (retrievalCost costFn [] r) (traceMaxCost costFn xs)
  | _ :: xs => traceMaxCost costFn xs

theorem retrievalCost_le_empty (costFn : CostFn) (f : List String) (r : Rule) :
    retrievalCost costFn f r ≤ retrievalCost costFn [] r :=
  retrievalCost_antitone (fun _ h => False.elim (List.not_mem_nil h)) (fun _ => Nat.le_refl _)

theorem soft_cost_never_hard_gate (cap : Nat) (costFn : CostFn) (u : Theory)
    (s : FocusState) (ks : List Act) (tStore : State)
    (hk : run u s.store ks = some tStore) :
    ∃ t, runFocus cap (traceMaxCost costFn ks) costFn u s (liftActs ks) = some t ∧
      t.store = tStore := by
  suffices ∀ (B : Nat), traceMaxCost costFn ks ≤ B →
      ∃ t, runFocus cap B costFn u s (liftActs ks) = some t ∧ t.store = tStore from
    this (traceMaxCost costFn ks) (Nat.le_refl _)
  induction ks generalizing s with
  | nil =>
    intro B _
    simp [run] at hk
    subst tStore
    exact ⟨s, rfl, rfl⟩
  | cons a ks ih =>
    intro B hB
    simp only [run, Option.bind_eq_some] at hk
    obtain ⟨mStore, ha, hks⟩ := hk
    cases a with
    | give p =>
      simp only [traceMaxCost] at hB
      cases checked.mp ha with
      | give hp =>
        have hstep : stepFocus cap B costFn u s (.give p) =
            some ⟨{s.store with facts := add p s.store.facts}, promote cap p s.focus⟩ :=
          focusChecked.mpr (.give hp)
        obtain ⟨t, ht, hts⟩ := ih ⟨{s.store with facts := add p s.store.facts}, promote cap p s.focus⟩ hks B hB
        exact ⟨t, by simp [liftActs, runFocus, hstep, ht], hts⟩
    | offer id =>
      simp only [traceMaxCost] at hB
      cases checked.mp ha with
      | offer ho =>
        have hstep : stepFocus cap B costFn u s (.offer id) =
            some ⟨{s.store with offers := add id s.store.offers}, s.focus⟩ :=
          focusChecked.mpr (.offer ho)
        obtain ⟨t, ht, hts⟩ := ih ⟨{s.store with offers := add id s.store.offers}, s.focus⟩ hks B hB
        exact ⟨t, by simp [liftActs, runFocus, hstep, ht], hts⟩
    | use r =>
      simp only [traceMaxCost] at hB
      have hrB : retrievalCost costFn s.focus r ≤ B :=
        Nat.le_trans (retrievalCost_le_empty costFn s.focus r) (Nat.le_trans (Nat.le_max_left _ _) hB)
      have hrestB : traceMaxCost costFn ks ≤ B :=
        Nat.le_trans (Nat.le_max_right _ _) hB
      cases checked.mp ha with
      | use hr ho ps mode =>
        have hstep : stepFocus cap B costFn u s (.use r) =
            some ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
                  promote cap r.conclusion s.focus⟩ :=
          focusChecked.mpr (.use hr ho ps mode hrB)
        obtain ⟨t, ht, hts⟩ :=
          ih ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
              promote cap r.conclusion s.focus⟩ hks B hrestB
        exact ⟨t, by simp [liftActs, runFocus, hstep, ht], hts⟩

/-- Hard right-frontier gate comparator: blocks any `use r` if a required fact is
    neither in `focus` nor on the right frontier `onFrontier`, regardless of budget. -/
def stepHardGate (onFrontier : String → Bool) (cap : Nat) (u : Theory)
    (s : FocusState) : FocusAct → Option FocusState
  | .use r =>
    if ready u s.store r && (reqFacts r).all (fun p => decide (p ∈ s.focus) || onFrontier p) then
      some ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
            promote cap r.conclusion s.focus⟩
    else none
  | a => stepFocus cap 0 zeroCost u s a

/-! ### 7. Concrete Witnesses on Real `Dens` Slices (`Taxi`, `Skate`, `Film`) -/

namespace Taxi

/-- At `e12` in `wend-catch`, `p_fixed` was disclosed in the lead-in (off the
    right frontier and evicted from bounded focus `[p_mix, c_free]`).
    - Under a hard RFC gate, `use R_same` is permanently blocked.
    - Under soft attachment cost (`cRF = 1, cOff = 2`), `use R_same` is blocked
      at budget `1`, succeeds at budget `2` (never a hard gate!), AND succeeds
      at budget `0` after a relevant callback `recall "p_fixed"`, while an
      irrelevant callback `recall "p_pub"` leaves it blocked! -/
def e12Focus : FocusState :=
  ⟨{x1 with facts := "c_free" :: x1.facts, offers := ["R_same"]}, ["p_mix", "c_free"]⟩

def e12Frontier : String → Bool
  | "p_mix" | "c_free" | "c_same" => true
  | _ => false

theorem hard_gate_blocks_R_same :
    stepHardGate e12Frontier 3 u e12Focus (.use R_same) = none := by decide

theorem soft_cost_R_same_and_callbacks :
    let cost := attachCost e12Frontier 1 2
    -- Blocked at budget 1 without callback
    stepFocus 3 1 cost u e12Focus (.use R_same) = none ∧
    -- Accessible at budget 2 (soft cost, never a permanent hard gate)
    (stepFocus 3 2 cost u e12Focus (.use R_same)).isSome = true ∧
    -- Relevant callback `recall p_fixed` unlocks R_same at budget 0 (cap = 3)
    (runFocus 3 0 cost u e12Focus [.recall "p_fixed", .use R_same]).isSome = true ∧
    -- Irrelevant callback `recall p_pub` leaves R_same blocked even at budget 1
    runFocus 3 1 cost u e12Focus [.recall "p_pub", .use R_same] = none := by
  decide

/-- Failure of `xyx = xy` directly on the `Taxi` slice (`R_never` needs `p_two`
    and `p_pub`; intervening facts `p_fixed`, `p_pub` evict `p_two` from cap-2 focus,
    then repeating `give "p_two"` restores `["p_two", "p_pub"]` and unlocks `R_never`). -/
theorem taxi_leftRegular_fails :
    let s0 : FocusState := ⟨{facts := ["p_pub", "p_fixed", "p_mix"], offers := ["R_never"]}, []⟩
    let x : List FocusAct := [.give "p_two"]
    let y : List FocusAct := [.give "p_fixed", .give "p_pub"]
    let z : List FocusAct := [.use R_never]
    runFocus 2 0 unitCost u s0 (x ++ y ++ z) = none ∧
    (runFocus 2 0 unitCost u s0 (x ++ y ++ x ++ z)).isSome = true := by
  decide

end Taxi

namespace Skate

/-- In `bp3-e05-skate` at `e36`, `s_many` and `s_used` came from `e29` (inside
    the closed `[1, 30]` span, off the strict right frontier at `e36`).
    A hard RFC gate blocks `T_site` and `T_many`, whereas soft attachment cost
    merely prices their retrieval (`cost = 2` for off-frontier premises) and
    never permanently blocks the reveal. -/
def e36Focus : FocusState :=
  ⟨{before with offers := ["T_site", "T_many", "T_half", "T_used"]}, ["s_fast", "s_vent"]⟩

def e36Frontier : String → Bool
  | "s_fast" | "s_vent" => true
  | _ => false

theorem hard_gate_blocks_skate_reveal :
    stepHardGate e36Frontier 3 u e36Focus (.use T_site) = none ∧
    stepHardGate e36Frontier 3 u e36Focus (.use T_many) = none := by decide

theorem soft_cost_allows_skate_reveal :
    let cost := attachCost e36Frontier 1 2
    stepFocus 3 1 cost u e36Focus (.use T_site) = none ∧
    (stepFocus 3 2 cost u e36Focus (.use T_site)).isSome = true ∧
    (runFocus 3 0 cost u e36Focus [.recall "s_used", .use T_site]).isSome = true := by
  decide

end Skate

namespace Film

/-- Unsoundness of treating an eRST `causal-result` edge as a hard-bypass rule:
    `counterModel` satisfies every admitted entailment in `Film.u` while making
    `c_pack` true and `c_hop` false. Admitting contradicted `X_enable` solely
    from its discourse `"so"` edge would violate `counterModel`; the typed focus
    checker rejects it even under zero retrieval cost. -/
def counterModel : Model u where
  holds p := p = "c_pack"
  sound := by
    intro r hr hk inputs
    simp only [Theory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hr
    have hmem : r ∈ u.rules := hr.1.1.1.1
    simp only [u, List.mem_cons, List.not_mem_nil, or_false] at hmem
    rcases hmem with rfl | rfl | rfl | rfl | rfl
    · simp [X_enable, Theory.permits] at hr
    · have hw : "c_word" = "c_pack" := inputs "c_word" (by decide)
      exact False.elim ((by decide : "c_word" ≠ "c_pack") hw)
    · simp [R_fit] at hk
    · simp [R_why] at hk
    · simp [R_why2] at hk

theorem discourse_shortcut_unsound :
    let s : FocusState := ⟨{facts := ["c_pack"], offers := ["X_enable"]}, ["c_pack"]⟩
    TrueAt counterModel s.store ∧ ¬ counterModel.holds X_enable.conclusion ∧
    stepFocus 2 10 zeroCost u s (.use X_enable) = none := by
  refine ⟨?_, ?_, by decide⟩
  · intro p hp
    simp [counterModel] at hp ⊢
    exact hp
  · intro h
    simp [counterModel, X_enable] at h

end Film

end Dens
