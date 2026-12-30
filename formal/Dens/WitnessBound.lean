import Dens.WitnessKernel

/-!
# Mutually Inductive Height-Bounded Semantics for Witness-Dependent Inference

Unlike PR #3's `Dens.Bound` — where `Within` only recursed on facts because witnesses
could never feed back into derivations — in `Dens.Witness`, a height-`n+1` fact can
depend on a height-`n` explanatory witness, which in turn depends on height-`n-1` facts
and witnesses.

We formalize three mutually inductive declarative judgments:
- `WWithinFact u g o n p`: fact `p` is derivable within height `n`;
- `WWithinWit u g o n r`: witness `r` is usable within height `n`;
- `WWithinReq u g o n req`: witness requirement `req` is satisfied within height `n`.

We prove:
- `wBounded`: simultaneous iff characterization of `(wLayer u g o n).facts` and
  `(wLayer u g o n).used` via `WWithinFact` and `WWithinWit`.
- `wMoreBudget`: budget monotonicity `WExtends (wLayer u g o n) (wLayer u g o (n+1))`.
- `wLayerValid`: validity preservation for every finite height `n`.
- `wBoundedSound`: semantic soundness of facts, witnesses, and requirements under any `WModel u`.
-/

namespace Dens.Witness

/-- Recompute facts and witnesses up to derivation height `n` from givens and offers. -/
def wLayer (u : WTheory) (given offers : List String) : Nat → WState
  | 0 => ⟨given, offers, []⟩
  | n + 1 =>
    let prev := wLayer u given offers n
    let usable := u.rules.filter (wReady u prev)
    ⟨given ++ usable.map (·.conclusion), offers, usable⟩

theorem wOffered (u g o n) : (wLayer u g o n).offers = o := by
  cases n <;> rfl

mutual
  /-- Declarative height-bounded fact derivability with witness premises. -/
  inductive WWithinFact (u : WTheory) (g o : List String) : Nat → String → Prop where
    | base {n p} (h : p ∈ g) : WWithinFact u g o n p
    | derive {n r} (ok : u.admitRule r = true) (ho : r.cert.id ∈ o) (hk : r.kind = .entails)
        (ps : ∀ p ∈ r.premises, WWithinFact u g o n p)
        (ws : ∀ req ∈ r.witnessPremises, WWithinReq u g o n req) :
        WWithinFact u g o (n + 1) r.conclusion

  /-- Declarative height-bounded witness availability. -/
  inductive WWithinWit (u : WTheory) (g o : List String) : Nat → WRule → Prop where
    | useEntails {n r} (ok : u.admitRule r = true) (ho : r.cert.id ∈ o) (hk : r.kind = .entails)
        (ps : ∀ p ∈ r.premises, WWithinFact u g o n p)
        (ws : ∀ req ∈ r.witnessPremises, WWithinReq u g o n req) :
        WWithinWit u g o (n + 1) r
    | useKnown {n r} (ok : u.admitRule r = true) (ho : r.cert.id ∈ o)
        (ps : ∀ p ∈ r.premises, WWithinFact u g o n p)
        (ws : ∀ req ∈ r.witnessPremises, WWithinReq u g o n req)
        (hc : WWithinFact u g o n r.conclusion) :
        WWithinWit u g o (n + 1) r

  /-- Declarative height-bounded witness-requirement satisfaction. -/
  inductive WWithinReq (u : WTheory) (g o : List String) : Nat → WReq → Prop where
    | sat {n req w} (hw : WWithinWit u g o n w) (hm : req.matchesRule w = true) :
        WWithinReq u g o n req
end

theorem wWeaken {u g o} : ∀ n,
    (∀ p, WWithinFact u g o n p → WWithinFact u g o (n + 1) p) ∧
    (∀ r, WWithinWit u g o n r → WWithinWit u g o (n + 1) r) ∧
    (∀ req, WWithinReq u g o n req → WWithinReq u g o (n + 1) req)
  | 0 => by
    refine ⟨?_, ?_, ?_⟩
    · intro p hp; cases hp with | base h => exact .base h
    · intro r hr; cases hr
    · intro req hreq; cases hreq with | sat hw _ => cases hw
  | n + 1 => by
    have ⟨ihF, ihW, ihR⟩ := wWeaken (u := u) (g := g) (o := o) n
    have hW : ∀ r, WWithinWit u g o (n + 1) r → WWithinWit u g o (n + 2) r := by
      intro r hr
      cases hr with
      | useEntails ok ho hk ps ws =>
        exact .useEntails ok ho hk (fun x hx => ihF x (ps x hx)) (fun q hq => ihR q (ws q hq))
      | useKnown ok ho ps ws hc =>
        exact .useKnown ok ho (fun x hx => ihF x (ps x hx)) (fun q hq => ihR q (ws q hq)) (ihF _ hc)
    refine ⟨?_, hW, ?_⟩
    · intro p hp
      cases hp with
      | base h => exact .base h
      | derive ok ho hk ps ws =>
        exact .derive ok ho hk (fun x hx => ihF x (ps x hx)) (fun q hq => ihR q (ws q hq))
    · intro req hreq
      cases hreq with
      | sat hw hm => exact .sat (hW _ hw) hm

theorem wWeakenFact {u g o n p} (h : WWithinFact u g o n p) :
    WWithinFact u g o (n + 1) p := (wWeaken n).1 p h

theorem wWeakenWit {u g o n r} (h : WWithinWit u g o n r) :
    WWithinWit u g o (n + 1) r := (wWeaken n).2.1 r h

theorem wInLayer {u g o n r} :
    r ∈ (wLayer u g o (n + 1)).used ↔
      u.admitRule r = true ∧ r.cert.id ∈ o ∧
      (∀ p ∈ r.premises, p ∈ (wLayer u g o n).facts) ∧
      (∀ req ∈ r.witnessPremises, ∃ w ∈ (wLayer u g o n).used, req.matchesRule w = true) ∧
      (r.kind = .entails ∨ r.conclusion ∈ (wLayer u g o n).facts) := by
  simp only [wLayer, List.mem_filter, wReady, Bool.and_eq_true, decide_eq_true_eq,
    List.all_eq_true, Bool.or_eq_true, beq_iff_eq, WReq.sat_iff, wOffered]
  constructor
  · rintro ⟨_, ⟨⟨⟨⟨a, b⟩, c⟩, ws⟩, d⟩⟩
    exact ⟨a, b, c, ws, d⟩
  · rintro ⟨a, b, c, ws, d⟩
    have h := a
    simp only [WTheory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at h
    exact ⟨h.1.1.1.1, ⟨⟨⟨⟨a, b⟩, c⟩, ws⟩, d⟩⟩

theorem wBounded {u g o} : ∀ n,
    (∀ p, p ∈ (wLayer u g o n).facts ↔ WWithinFact u g o n p) ∧
    (∀ r, r ∈ (wLayer u g o n).used ↔ WWithinWit u g o n r)
  | 0 => by
    constructor
    · intro p
      constructor
      · exact fun h => .base h
      · intro h; cases h with | base h => exact h
    · intro r
      constructor
      · intro h; simp [wLayer] at h
      · intro h; cases h
  | n + 1 => by
    have ⟨ihF, ihW⟩ := wBounded (u := u) (g := g) (o := o) n
    have hReq : ∀ req, (∃ w ∈ (wLayer u g o n).used, req.matchesRule w = true) ↔
        WWithinReq u g o n req := by
      intro req
      constructor
      · rintro ⟨w, hw, hm⟩
        exact .sat ((ihW w).mp hw) hm
      · intro h
        cases h with
        | sat hw hm => exact ⟨_, (ihW _).mpr hw, hm⟩
    have hWit : ∀ r, r ∈ (wLayer u g o (n + 1)).used ↔ WWithinWit u g o (n + 1) r := by
      intro r
      rw [wInLayer]
      constructor
      · rintro ⟨ok, ho, ps, ws, mode⟩
        rcases mode with hk | hc
        · exact .useEntails ok ho hk
            (fun p hp => (ihF p).mp (ps p hp))
            (fun req hreq => (hReq req).mp (ws req hreq))
        · exact .useKnown ok ho
            (fun p hp => (ihF p).mp (ps p hp))
            (fun req hreq => (hReq req).mp (ws req hreq))
            ((ihF _).mp hc)
      · intro h
        cases h with
        | useEntails ok ho hk ps ws =>
          exact ⟨ok, ho,
            fun p hp => (ihF p).mpr (ps p hp),
            fun req hreq => (hReq req).mpr (ws req hreq),
            .inl hk⟩
        | useKnown ok ho ps ws hc =>
          exact ⟨ok, ho,
            fun p hp => (ihF p).mpr (ps p hp),
            fun req hreq => (hReq req).mpr (ws req hreq),
            .inr ((ihF _).mpr hc)⟩
    refine ⟨fun p => ?_, hWit⟩
    have decomp : p ∈ (wLayer u g o (n + 1)).facts ↔
        p ∈ g ∨ ∃ r ∈ (wLayer u g o (n + 1)).used, r.conclusion = p := by
      simp only [wLayer, List.mem_append, List.mem_map]
    rw [decomp]
    constructor
    · rintro (hg | ⟨r, hr, rfl⟩)
      · exact .base hg
      · cases (hWit r).mp hr with
        | useEntails ok ho hk ps ws => exact .derive ok ho hk ps ws
        | useKnown _ _ _ _ hc => exact wWeakenFact hc
    · intro h
      cases h with
      | base hg => exact .inl hg
      | derive ok ho hk ps ws =>
        exact .inr ⟨_, (hWit _).mpr (.useEntails ok ho hk ps ws), rfl⟩

theorem wBoundedFact {u g o n p} :
    p ∈ (wLayer u g o n).facts ↔ WWithinFact u g o n p := (wBounded n).1 p

theorem wBoundedWit {u g o n r} :
    r ∈ (wLayer u g o n).used ↔ WWithinWit u g o n r := (wBounded n).2 r

theorem wMoreBudget (u g o n) : WExtends (wLayer u g o n) (wLayer u g o (n + 1)) := by
  refine ⟨fun _ h => wBoundedFact.mpr (wWeakenFact (wBoundedFact.mp h)),
    by simp [wOffered],
    fun _ h => wBoundedWit.mpr (wWeakenWit (wBoundedWit.mp h))⟩

theorem wLayerValid {u g o n} (hg : ∀ x ∈ g, u.admitFact x = true) :
    WValid u (wLayer u g o n) := by
  constructor
  · intro x hx
    cases wBoundedFact.mp hx with
    | base h => exact hg _ h
    | derive ok _ _ _ _ =>
      simp only [WTheory.admitRule, Bool.and_eq_true] at ok
      exact ok.2
  · intro r hr
    cases wBoundedWit.mp hr with
    | useEntails ok ho hk ps ws =>
      refine ⟨ok, by rw [wOffered]; exact ho,
        fun p hp => wBoundedFact.mpr (wWeakenFact (ps p hp)),
        fun req hreq => ?_,
        wBoundedFact.mpr (.derive ok ho hk ps ws)⟩
      cases ws req hreq with
      | sat hw hm => exact ⟨_, wBoundedWit.mpr (wWeakenWit hw), hm⟩
    | useKnown ok ho ps ws hc =>
      refine ⟨ok, by rw [wOffered]; exact ho,
        fun p hp => wBoundedFact.mpr (wWeakenFact (ps p hp)),
        fun req hreq => ?_,
        wBoundedFact.mpr (wWeakenFact hc)⟩
      cases ws req hreq with
      | sat hw hm => exact ⟨_, wBoundedWit.mpr (wWeakenWit hw), hm⟩

theorem wBoundedSound {u g o} {m : WModel u} (givens : ∀ x ∈ g, m.holds x) :
    ∀ n, (∀ p, WWithinFact u g o n p → m.holds p) ∧
         (∀ r, WWithinWit u g o n r → u.admitRule r = true ∧ m.wHolds r) ∧
         (∀ req, WWithinReq u g o n req →
           ∃ w, u.admitRule w = true ∧ m.wHolds w ∧ req.matchesRule w = true)
  | 0 => by
    refine ⟨?_, ?_, ?_⟩
    · intro p hp; cases hp with | base h => exact givens _ h
    · intro r hr; cases hr
    · intro req hreq; cases hreq with | sat hw _ => cases hw
  | n + 1 => by
    have ⟨ihF, ihW, ihR⟩ := wBoundedSound (o := o) givens n
    have hW : ∀ r, WWithinWit u g o (n + 1) r → u.admitRule r = true ∧ m.wHolds r := by
      intro r hr
      cases hr with
      | useEntails ok _ hk ps ws =>
        exact ⟨ok, m.witnessSound _ ok (fun x hx => ihF x (ps x hx))
          (fun q hq => ihR q (ws q hq)) (.inl hk)⟩
      | useKnown ok _ ps ws hc =>
        exact ⟨ok, m.witnessSound _ ok (fun x hx => ihF x (ps x hx))
          (fun q hq => ihR q (ws q hq)) (.inr (ihF _ hc))⟩
    refine ⟨?_, hW, ?_⟩
    · intro p hp
      cases hp with
      | base h => exact givens _ h
      | derive ok _ hk ps ws =>
        exact m.entailsSound _ ok hk (fun x hx => ihF x (ps x hx))
          (fun q hq => ihR q (ws q hq))
    · intro req hreq
      cases hreq with
      | sat hw hm =>
        obtain ⟨hadm, hwh⟩ := hW _ hw
        exact ⟨_, hadm, hwh, hm⟩

end Dens.Witness
