import Dens.FocusLaws
open Dens Lean

structure CostEntry where
  claim : String
  cost : Nat
  deriving FromJson

structure FocusFrame where
  actions : List FocusAct
  costs : List CostEntry := []
  defaultCost : Nat := 1
  frontier : List String := []
  deriving FromJson

structure FocusRequest where
  theory : Theory
  mode : String := "lru"
  cap : Nat := 4
  budget : Nat := 1
  frames : List FocusFrame
  deriving FromJson

def lookupCost (entries : List CostEntry) (defaultCost : Nat) : CostFn :=
  fun p => match entries.find? (·.claim == p) with
    | some e => e.cost
    | none => defaultCost

def inFrontier (front : List String) : String → Bool :=
  fun p => front.contains p

def stepMode (mode : String) (cap budget : Nat) (costFn : CostFn)
    (front : String → Bool) (u : Theory) (s : FocusState) (a : FocusAct) :
    Option FocusState :=
  match mode with
  | "lru" => stepFocus cap budget costFn u s a
  | "fifo" => stepFIFO cap budget costFn u s a
  | "hard_gate" => stepHardGate front cap u s a
  | _ => none

def replayFocusRequest (req : FocusRequest) : Except String Json := do
  unless ["lru", "fifo", "hard_gate"].contains req.mode do
    throw s!"unknown mode: {req.mode}"
  let mut state : FocusState := {}
  let mut rows := #[]
  let mut acceptedKernel := #[]
  for frame in req.frames do
    let costFn := lookupCost frame.costs frame.defaultCost
    let front := inFrontier frame.frontier
    let mut results := #[]
    for act in frame.actions do
      let next := stepMode req.mode req.cap req.budget costFn front req.theory state act
      results := results.push next.isSome
      if let some t := next then
        for ka in eraseActs [act] do
          acceptedKernel := acceptedKernel.push ka
        state := t
    rows := rows.push (Json.mkObj [
      ("ok", toJson results),
      ("facts", toJson state.store.facts),
      ("offers", toJson state.store.offers),
      ("used", toJson (state.store.used.map (·.cert.id))),
      ("focus", toJson state.focus)
    ])
  -- Independently verify kernel soundness of the erased accepted trace
  unless run req.theory {} acceptedKernel.toList == some state.store do
    throw "erased accepted trace did not replay in Dens.Kernel"
  return Json.arr rows

def main : IO Unit := do
  let input ← (← IO.getStdin).getLine
  match Json.parse input >>= fromJson? >>= replayFocusRequest with
  | .error e => throw (IO.userError e)
  | .ok output => IO.println output.compress
