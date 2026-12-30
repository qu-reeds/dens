import Dens.Kernel

namespace Dens.Film
/- The six-row witness.json table in kept-row rank order [0,1,2,12,13,14].
   A three-bit destination field suffices. Model the payload, not the CPU. -/
inductive Layout where | packed | split deriving DecidableEq

def decode (edge : Nat) := (edge / 8, edge % 8)

theorem unpack (code next : Nat) (h : next < 8) :
    decode (code * 8 + next) = (code, next) := by
  simp only [decode, Prod.mk.injEq]
  omega

def entry (layout : Layout) (i : Nat) : Nat × Nat :=
  match layout with
  | .packed => decode ([5, 11, 12, 16, 25, 26][i]?.getD 0)
  | .split => ([0, 1, 1, 2, 3, 3][i]?.getD 0, [5, 3, 4, 0, 1, 2][i]?.getD 0)

def hop (layout : Layout) (i : Nat) : String × Nat :=
  let (code, dest) := entry layout i
  (["\x02", " ", "a banana!!!!", "a banana,"][code]?.getD "", dest)

def walk (l : Layout) (i : Nat) : Nat → List (String × Nat)
  | 0 => []
  | n+1 => hop l i :: walk l (hop l i).2 n

def Whole (l : Layout) := walk l 5 6 =
  [("a banana,", 2), (" ", 4), ("a banana,", 1), (" ", 3), ("a banana!!!!", 0), ("\x02", 5)]

theorem both : Whole .packed ∧ Whole .split := by
  unfold Whole
  decide

theorem falseNecessity : ¬ ∀ l, Whole l → l = .packed := by
  intro h
  cases h .split both.2

theorem sameBytesDifferentDest :
    (hop .split 4).1 = (hop .split 5).1 ∧ (hop .split 4).2 ≠ (hop .split 5).2 := by decide

def bytes (l : Layout) (n : Nat) := (if l = .packed then 4 else 8) * n

theorem budgetWindow (n b : Nat) :
    (bytes .packed n ≤ b ∧ ¬ bytes .split n ≤ b) ↔ 4*n ≤ b ∧ b < 8*n := by
  simp [bytes]
end Dens.Film

namespace Dens.Taxi
/- A month includes its year. Assume faithful formatting in one root. -/
abbrev Month := Nat × Nat
def fixed (_source pickup : Month) := (pickup, "part-0.csv")
def published (source pickup : Month) := (pickup, source)
theorem collision (a b p q : Month) : fixed a p = fixed b q ↔ p = q := by simp [fixed]
theorem distinct {a b : Month} (diff : a ≠ b) (p q : Month) :
    published a p ≠ published b q := by simp [published, diff]

def jan : Month := (2024, 1)
def feb : Month := (2024, 2)
theorem twoInputs : jan ≠ feb ∧ fixed jan jan = fixed feb jan ∧
    fixed jan jan ≠ fixed feb feb := by decide

/-- Three January pickups arrive first, another arrives from February.
    Overwriting and joining early lose different contributions. -/
def counts (early replace : Bool) : Nat :=
  let first := [5, 20, 31]
  let late := [31]
  (if early then first else if replace then late else first ++ late).length

theorem losses : counts false false = 4 ∧ counts true false = 3 ∧ counts false true = 1 := by
  decide
end Dens.Taxi
