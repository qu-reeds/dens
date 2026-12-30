import Dens.Domain
import Dens.ObsEquiv

/-!
# Concrete Domain Probes and Discharged `WModel` Soundness

Formalizes the two domain probes used to discover and test explanatory opportunities
without seeing reserved questions:

1. **Banana-row functional-dependency counterexample (`BananaProbe`)**:
   - Proves on the exact 6-row banana table (`Dens.Film.hop`) that `word ↛ next_row`
     (witnessed by ranks 4 & 5, rows 13 & 14: both emit `"a banana,"` with destinations
     `1 ≠ 2`, and by ranks 1 & 2, rows 1 & 2: both emit `" "` with destinations `3 ≠ 4`).
   - Proves `next_row` is injective on kept rows (`nextRowInjective`) and layout-invariant
     across all 6 kept rows (`layoutInvariantAllRows`).
   - Discharges `WModel BananaProbe.u` against actual `Dens.Film` propositions.
   - Proves capability enrichment at fixed accepted facts for BOTH layout-invariance
     transfer (`c_layout` via `explainsAvoid "c_hop" "c_pack"`) and the functional-dependency
     transfer probe (`c_need_next` via `W_fd_banana`).

2. **Wend publication-year transfer probe (`WendPubYearProbe`)**:
   - Proves the exact minimal-key characterization: a source projection `k : Month → α`
     separates all distinct input files iff `Function.Injective k` (`separates_iff_injective`).
   - Proves that BOTH strict projections fail: `pubYear` (`from-{file_year}.csv`) collides
     on `(2024, 1)` vs `(2024, 2)` (`pubYearCollides`), and `pubMonthOnly`
     (`from-{file_month}.csv`) collides across years on `(2024, 1)` vs `(2025, 1)`
     (`pubMonthOnlyCollides`).
   - Discharges `WModel WendPubYearProbe.u` against actual `Dens.Taxi` path functions.
   - Proves capability enrichment at fixed accepted facts: recording the injective-key
     witness `W_key_inj` for the already-accepted `c_never` keeps `facts` identical while
     unlocking the typed derivation of `c_pub_year_collides`.
-/

namespace Dens.Witness

/-! ## Probe 1: Banana-Row Functional-Dependency Counterexample -/

namespace BananaProbe

theorem row13_row14_fd_counterexample :
    (Film.hop .packed 4).1 = (Film.hop .packed 5).1 ∧
    (Film.hop .packed 4).2 ≠ (Film.hop .packed 5).2 := by decide

theorem row1_row2_fd_counterexample :
    (Film.hop .packed 1).1 = (Film.hop .packed 2).1 ∧
    (Film.hop .packed 1).2 ≠ (Film.hop .packed 2).2 := by decide

/-- No function from emitted word to next kept-row rank agrees with the banana table.
    Therefore `next_row` cannot be stored inside the word dictionary instead of per row. -/
theorem wordDoesNotDetermineNext :
    ¬ ∃ f : String → Nat, ∀ i < 6, f (Film.hop .packed i).1 = (Film.hop .packed i).2 := by
  rintro ⟨f, hf⟩
  have h4 := hf 4 (by omega)
  have h5 := hf 5 (by omega)
  have ⟨hw, hd⟩ := row13_row14_fd_counterexample
  rw [hw] at h4
  exact hd (h4.symm.trans h5)

/-- On the 6 kept rows, the destination rank is injective (a permutation of ranks 0..5). -/
theorem nextRowInjective :
    ∀ i < 6, ∀ j < 6, (Film.hop .packed i).2 = (Film.hop .packed j).2 → i = j := by
  decide

/-- Packed and split layouts produce identical `(word, dest)` on every kept row. -/
theorem layoutInvariantAllRows :
    ∀ i < 6, Film.hop .packed i = Film.hop .split i := by
  decide

/-- All layouts in `Film.Layout` produce the whole banana walk. -/
theorem wholeAllLayouts : ∀ l : Film.Layout, Film.Whole l := by
  intro l; cases l
  · exact Film.both.1
  · exact Film.both.2

def ev : List String := ["ev_wit", "ev_open"]

def rHop : WRule :=
  ⟨⟨"R_hop", .verified, ["ev_wit"], []⟩, .entails, ["c_word", "c_entry"], [], "c_hop"⟩

def wFdBanana : WRule :=
  ⟨⟨"W_fd_banana", .verified, ["ev_wit"], []⟩, .mechanism, ["c_entry", "c_row_table"], [], "c_entry"⟩

/-- Witness-dependent transfer: an explanatory witness for `c_hop` that avoids `c_pack`
    licenses layout invariance `c_layout`. -/
def rLayoutTransfer : WRule :=
  ⟨⟨"R_layout_transfer", .verified, ["ev_wit", "ev_open"], []⟩, .entails,
    [], [.explainsAvoid "c_hop" "c_pack"], "c_layout"⟩

/-- Witness-dependent transfer: given word sharing (`c_share`) and the banana-row FD
    counterexample witness (`W_fd_banana`), derive `c_need_next` (the dictionary cannot
    hold `next_row`; each kept row needs its own destination field). -/
def rNeedNextTransfer : WRule :=
  ⟨⟨"R_need_next_transfer", .verified, ["ev_wit"], []⟩, .entails,
    ["c_share"], [.hasRule "W_fd_banana"], "c_need_next"⟩

def u : WTheory := {
  facts := [
    ⟨"c_word", .verified, ["ev_wit"], []⟩,
    ⟨"c_entry", .verified, ["ev_wit", "ev_open"], []⟩,
    ⟨"c_pack", .verified, ["ev_open"], []⟩,
    ⟨"c_hop", .verified, ["ev_wit", "ev_open"], []⟩,
    ⟨"c_share", .supported, ["ev_wit"], []⟩,
    ⟨"c_row_table", .verified, ["ev_wit"], []⟩,
    ⟨"c_layout", .verified, ["ev_wit", "ev_open"], []⟩,
    ⟨"c_need_next", .verified, ["ev_wit"], []⟩
  ]
  rules := [rHop, wFdBanana, rLayoutTransfer, rNeedNextTransfer]
  sources := ev
  assumptions := []
}

def holds : String → Prop
  | "c_word" => ∀ i < 6, (Film.hop .packed i).1 = (Film.hop .split i).1
  | "c_entry" => ∀ i < 6, Film.hop .packed i = Film.hop .split i
  | "c_pack" => Film.bytes .packed 1 = 4
  | "c_hop" => Film.Whole .packed
  | "c_share" => ∃ i < 6, ∃ j < 6, i ≠ j ∧ (Film.hop .packed i).1 = (Film.hop .packed j).1
  | "c_row_table" =>
      (Film.hop .packed 4).1 = (Film.hop .packed 5).1 ∧
      (Film.hop .packed 4).2 ≠ (Film.hop .packed 5).2
  | "c_layout" => ∀ l : Film.Layout, Film.Whole l
  | "c_need_next" => ¬ ∃ f : String → Nat, ∀ i < 6, f (Film.hop .packed i).1 = (Film.hop .packed i).2
  | _ => False

def wHolds (r : WRule) : Prop :=
  match r.cert.id with
  | "R_hop" => ∀ l : Film.Layout, Film.Whole l
  | "W_fd_banana" =>
      (Film.hop .packed 4).1 = (Film.hop .packed 5).1 ∧
      (Film.hop .packed 4).2 ≠ (Film.hop .packed 5).2
  | "R_layout_transfer" => ∀ l : Film.Layout, Film.Whole l
  | "R_need_next_transfer" =>
      ¬ ∃ f : String → Nat, ∀ i < 6, f (Film.hop .packed i).1 = (Film.hop .packed i).2
  | _ => False

/-- Discharged witness-dependent soundness model over the actual banana table. -/
def model : WModel u where
  holds := holds
  wHolds := wHolds
  entailsSound := by
    intro r hr hk hps hws
    simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hr
    have hmem : r ∈ [rHop, wFdBanana, rLayoutTransfer, rNeedNextTransfer] := hr.1.1.1.1
    simp only [List.mem_cons, List.not_mem_nil, or_false] at hmem
    rcases hmem with rfl | rfl | rfl | rfl
    · exact Film.both.1
    · cases hk
    · obtain ⟨w, hwa, hwh, hm⟩ := hws (.explainsAvoid "c_hop" "c_pack") (by decide)
      simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hwa
      have hwmem : w ∈ [rHop, wFdBanana, rLayoutTransfer, rNeedNextTransfer] := hwa.1.1.1.1
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hwmem
      rcases hwmem with rfl | rfl | rfl | rfl
      · exact hwh
      · simp [WReq.matchesRule, wFdBanana] at hm
      · simp [WReq.matchesRule, rLayoutTransfer] at hm
      · simp [WReq.matchesRule, rNeedNextTransfer] at hm
    · obtain ⟨w, hwa, hwh, hm⟩ := hws (.hasRule "W_fd_banana") (by decide)
      simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hwa
      have hwmem : w ∈ [rHop, wFdBanana, rLayoutTransfer, rNeedNextTransfer] := hwa.1.1.1.1
      simp only [List.mem_cons, List.not_mem_nil, or_false] at hwmem
      rcases hwmem with rfl | rfl | rfl | rfl
      · simp [WReq.matchesRule, rHop] at hm
      · rintro ⟨f, hf⟩
        have h4 := hf 4 (by omega)
        have h5 := hf 5 (by omega)
        rw [hwh.1] at h4
        exact hwh.2 (h4.symm.trans h5)
      · simp [WReq.matchesRule, rLayoutTransfer] at hm
      · simp [WReq.matchesRule, rNeedNextTransfer] at hm
  witnessSound := by
    intro r hr hps hws _
    simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hr
    have hmem : r ∈ [rHop, wFdBanana, rLayoutTransfer, rNeedNextTransfer] := hr.1.1.1.1
    simp only [List.mem_cons, List.not_mem_nil, or_false] at hmem
    rcases hmem with rfl | rfl | rfl | rfl
    · exact wholeAllLayouts
    · exact hps "c_row_table" (by decide)
    · exact wholeAllLayouts
    · exact wordDoesNotDetermineNext

/-- Starting state where all base facts (including `c_hop` and `c_entry`) are already accepted,
    but neither explanatory witness (`R_hop` nor `W_fd_banana`) has been used yet. -/
def sBase : WState :=
  ⟨["c_hop", "c_pack", "c_word", "c_entry", "c_share", "c_row_table"],
   ["R_hop", "W_fd_banana"], []⟩

def sAfterHop : WState := { sBase with used := [rHop] }
def sAfterFd : WState := { sBase with used := [wFdBanana] }

/-- Fixed-fact capability enrichment on the banana probe:
    1. Using `R_hop` keeps `facts` identical and unlocks `c_layout`.
    2. Using `W_fd_banana` keeps `facts` identical and unlocks `c_need_next`. -/
theorem bananaCapEnriched :
    (wStep u sBase (.use rHop) = some sAfterHop ∧
      sAfterHop.facts = sBase.facts ∧
      FactCapEnriched u sBase sAfterHop) ∧
    (wStep u sBase (.use wFdBanana) = some sAfterFd ∧
      sAfterFd.facts = sBase.facts ∧
      FactCapEnriched u sBase sAfterFd) := by
  have h1 : wStep u sBase (.use rHop) = some sAfterHop := by decide
  have h2 : wStep u sBase (.use wFdBanana) = some sAfterFd := by decide
  let xs1 : List WAct := [.offer "R_layout_transfer", .use rLayoutTransfer]
  let t1 : WState := ⟨"c_layout" :: sAfterHop.facts, "R_layout_transfer" :: sAfterHop.offers,
    rLayoutTransfer :: sAfterHop.used⟩
  let xs2 : List WAct := [.offer "R_need_next_transfer", .use rNeedNextTransfer]
  let t2 : WState := ⟨"c_need_next" :: sAfterFd.facts, "R_need_next_transfer" :: sAfterFd.offers,
    rNeedNextTransfer :: sAfterFd.used⟩
  refine ⟨⟨h1, rfl, wExtends_factCapLe (wGrows (wChecked.mp h1)),
      xs1, t1, "c_layout", by decide, by decide, by decide, by decide⟩,
    ⟨h2, rfl, wExtends_factCapLe (wGrows (wChecked.mp h2)),
      xs2, t2, "c_need_next", by decide, by decide, by decide, by decide⟩⟩

end BananaProbe

/-! ## Probe 2: Wend Publication-Year Transfer Probe -/

namespace WendPubYearProbe

def Injective {α β : Type} (f : α → β) : Prop :=
  ∀ a b, f a = f b → a = b

/-- Naming part by pickup month only (`part-{month:02d}.csv`). -/
def pickupName (_source pickup : Taxi.Month) : Taxi.Month × Nat := (pickup, pickup.2)

/-- Naming part by publication year only (`from-{file_year:04d}.csv`). -/
def pubYear (source pickup : Taxi.Month) : Taxi.Month × Nat := (pickup, source.1)

/-- Naming part by publication month only (`from-{file_month:02d}.csv`), omitting year. -/
def pubMonthOnly (source pickup : Taxi.Month) : Taxi.Month × Nat := (pickup, source.2)

/-- Generic key-based naming scheme `(pickup, key source)`. -/
def keyedName {α : Type} (key : Taxi.Month → α) (source pickup : Taxi.Month) : Taxi.Month × α :=
  (pickup, key source)

/-- **Minimal Separating Key Characterization.**
    A filename scheme `(pickup, key source)` prevents all cross-file collisions iff
    `key` is injective on source identity `(file_year, file_month)`. -/
theorem separates_iff_injective {α : Type} (key : Taxi.Month → α) :
    (∀ a b p q : Taxi.Month, a ≠ b → keyedName key a p ≠ keyedName key b q) ↔
    Injective key := by
  constructor
  · intro h a b hab
    by_cases heq : a = b
    · exact heq
    · exfalso
      have hne := h a b Taxi.jan Taxi.jan heq
      exact hne (by simp [keyedName, hab])
  · intro hinj a b p q hne heq
    simp only [keyedName, Prod.mk.injEq] at heq
    exact hne (hinj a b heq.2)

/-- **Wend Publication-Year Counterexample.**
    Even though `pubYear` includes a publication attribute of the input file (`file_year`),
    `2024-01` and `2024-02` are distinct files with the same publication year `2024`, so
    both write `from-2024.csv` into January's pickup directory. -/
theorem pubYearCollides :
    Taxi.jan ≠ Taxi.feb ∧
    pubYear Taxi.jan Taxi.jan = pubYear Taxi.feb Taxi.jan ∧
    ¬ Injective (Prod.fst : Taxi.Month → Nat) := by
  refine ⟨by decide, by decide, ?_⟩
  intro hinj
  have h : Taxi.jan = Taxi.feb := hinj Taxi.jan Taxi.feb rfl
  cases h

/-- **Dual Cross-Year Counterexample.**
    Naming by publication month without year (`from-01.csv`) collides across years
    on `(2024, 1)` vs `(2025, 1)`. -/
theorem pubMonthOnlyCollides :
    let jan25 : Taxi.Month := (2025, 1)
    Taxi.jan ≠ jan25 ∧
    pubMonthOnly Taxi.jan Taxi.jan = pubMonthOnly jan25 Taxi.jan ∧
    ¬ Injective (Prod.snd : Taxi.Month → Nat) := by
  refine ⟨by decide, by decide, ?_⟩
  intro hinj
  have h : Taxi.jan = (2025, 1) := hinj Taxi.jan (2025, 1) rfl
  cases h

/-- Full publication `(file_year, file_month)` key is injective and separates all pairs. -/
theorem publishedKeyInjective : Injective (id : Taxi.Month → Taxi.Month) :=
  fun _ _ h => h

def ev : List String := ["ev_wit", "ev_z3"]

def rNever : WRule :=
  ⟨⟨"R_never", .verified, ["ev_wit"], []⟩, .entails, ["p_pub", "p_two"], [], "c_never"⟩

/-- Explanatory mechanism witness making explicit WHY `R_never` works:
    the filename key must be injective on `(file_year, file_month)` (not merely some
    attribute of the source file). -/
def wKeyInj : WRule :=
  ⟨⟨"W_key_inj", .verified, ["ev_wit"], []⟩, .mechanism,
    ["p_two", "p_pub"], [.hasRule "R_never"], "c_never"⟩

/-- Witness-dependent transfer derivation for the reserved publication-year probe:
    given `p_mix` (shared pickup months possible), `p_same_pub_year` (two distinct files
    can share `file_year`), and the injective-key witness `W_key_inj`, derive
    `c_pub_year_collides`. -/
def rPubYearTransfer : WRule :=
  ⟨⟨"R_pub_year_transfer", .verified, ["ev_wit"], []⟩, .entails,
    ["p_mix", "p_same_pub_year"], [.hasRule "W_key_inj"], "c_pub_year_collides"⟩

def u : WTheory := {
  facts := [
    ⟨"p_two", .verified, ["ev_wit"], []⟩,
    ⟨"p_mix", .verified, ["ev_wit"], []⟩,
    ⟨"p_pub", .verified, ["ev_wit"], []⟩,
    ⟨"c_never", .verified, ["ev_wit", "ev_z3"], []⟩,
    ⟨"p_same_pub_year", .verified, ["ev_wit"], []⟩,
    ⟨"c_pub_year_collides", .verified, ["ev_wit"], []⟩
  ]
  rules := [rNever, wKeyInj, rPubYearTransfer]
  sources := ev
  assumptions := []
}

def holds : String → Prop
  | "p_two" => Taxi.jan ≠ Taxi.feb
  | "p_mix" => ∃ m : Taxi.Month, m = Taxi.jan
  | "p_pub" => Injective (id : Taxi.Month → Taxi.Month)
  | "c_never" => ∀ a b p q : Taxi.Month, a ≠ b → Taxi.published a p ≠ Taxi.published b q
  | "p_same_pub_year" => ∃ a b : Taxi.Month, a ≠ b ∧ a.1 = b.1
  | "c_pub_year_collides" => ∃ a b p : Taxi.Month, a ≠ b ∧ pubYear a p = pubYear b p
  | _ => False

def wHolds (r : WRule) : Prop :=
  match r.cert.id with
  | "R_never" => ∀ a b p q : Taxi.Month, a ≠ b → Taxi.published a p ≠ Taxi.published b q
  | "W_key_inj" =>
      ∀ {α : Type} (key : Taxi.Month → α),
        (∀ a b p q : Taxi.Month, a ≠ b → keyedName key a p ≠ keyedName key b q) ↔
        Injective key
  | "R_pub_year_transfer" => ∃ a b p : Taxi.Month, a ≠ b ∧ pubYear a p = pubYear b p
  | _ => False

/-- Discharged witness-dependent soundness model over `Dens.Taxi` path functions. -/
def model : WModel u where
  holds := holds
  wHolds := wHolds
  entailsSound := by
    intro r hr hk hps hws
    simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hr
    have hmem : r ∈ [rNever, wKeyInj, rPubYearTransfer] := hr.1.1.1.1
    simp only [List.mem_cons, List.not_mem_nil, or_false] at hmem
    rcases hmem with rfl | rfl | rfl
    · intro a b p q hne; exact Taxi.distinct hne p q
    · cases hk
    · have hsame : ∃ a b : Taxi.Month, a ≠ b ∧ a.1 = b.1 :=
        hps "p_same_pub_year" (by decide)
      have hmix : ∃ m : Taxi.Month, m = Taxi.jan :=
        hps "p_mix" (by decide)
      obtain ⟨a, b, hne, hy⟩ := hsame
      obtain ⟨m, _⟩ := hmix
      exact ⟨a, b, m, hne, by simp [pubYear, hy]⟩
  witnessSound := by
    intro r hr hps hws _
    simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at hr
    have hmem : r ∈ [rNever, wKeyInj, rPubYearTransfer] := hr.1.1.1.1
    simp only [List.mem_cons, List.not_mem_nil, or_false] at hmem
    rcases hmem with rfl | rfl | rfl
    · intro a b p q hne; exact Taxi.distinct hne p q
    · intro α key; exact separates_iff_injective key
    · exact ⟨Taxi.jan, Taxi.feb, Taxi.jan, by decide, by decide⟩

/-- State where `c_never` and `rNever` are already available, alongside `p_mix` and
    `p_same_pub_year`, but the injective-key witness `W_key_inj` has not yet been used. -/
def sBeforeKey : WState :=
  ⟨["c_never", "p_pub", "p_two", "p_mix", "p_same_pub_year"],
   ["R_never", "W_key_inj"], [rNever]⟩

def sAfterKey : WState := { sBeforeKey with used := [wKeyInj, rNever] }

/-- Fixed-fact capability enrichment on the Wend publication-year transfer probe:
    recording `W_key_inj` leaves `facts` strictly identical (`c_never` was already known),
    yet unlocks the typed derivation of `c_pub_year_collides`. -/
theorem wendPubYearCapEnriched :
    wStep u sBeforeKey (.use wKeyInj) = some sAfterKey ∧
    sAfterKey.facts = sBeforeKey.facts ∧
    FactCapEnriched u sBeforeKey sAfterKey := by
  have hstep : wStep u sBeforeKey (.use wKeyInj) = some sAfterKey := by decide
  let xs : List WAct := [.offer "R_pub_year_transfer", .use rPubYearTransfer]
  let t₂ : WState := ⟨"c_pub_year_collides" :: sAfterKey.facts,
    "R_pub_year_transfer" :: sAfterKey.offers,
    rPubYearTransfer :: sAfterKey.used⟩
  exact ⟨hstep, rfl, wExtends_factCapLe (wGrows (wChecked.mp hstep)),
    xs, t₂, "c_pub_year_collides", by decide, by decide, by decide, by decide⟩

end WendPubYearProbe

end Dens.Witness
