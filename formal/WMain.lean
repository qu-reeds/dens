import Dens
open Dens Dens.Witness Lean

structure WRequest where
  theory : WTheory
  budget : Option Nat
  frames : List (List WAct)
  deriving FromJson

/-- Record the first height layer containing each fact and witness under `wLayer`,
    independently of the order of proposed `use` commands. -/
def wHeights (u : WTheory) (given offers : List String) (budget : Nat) : List (String × Json) := Id.run do
  let mut facts := []
  let mut links := []
  let mut fs := []
  let mut rs := []
  for n in [:budget + 1] do
    let fcount := facts.length
    let lcount := links.length
    let s := wLayer u given offers n
    for p in s.facts do
      unless facts.contains p do
        facts := p :: facts
        fs := (p, toJson n) :: fs
    for r in s.used do
      unless links.contains r.cert.id do
        links := r.cert.id :: links
        rs := (r.cert.id, toJson n) :: rs
    if n > 0 && facts.length == fcount && links.length == lcount then break
  return [("depths", Json.mkObj fs), ("witnesses", Json.mkObj rs)]

/-- Replay a proposed witness-dependent trace, recording rejected attempts separately.
    The accepted subtrace must itself typecheck from the empty context via `wRun`. -/
def wReplayRequest (req : WRequest) : Except String Json := do
  let mut state : WState := {}
  let mut given := []
  let mut rows := #[]
  let mut accepted := #[]
  for frame in req.frames do
    let mut results := #[]
    for act in frame do
      let next := wStep req.theory state act
      results := results.push next.isSome
      if let some t := next then
        if let .give p := act then given := add p given
        accepted := accepted.push act
        state := t
    let levels := match req.budget with
      | none => []
      | some n => wHeights req.theory given state.offers n
    rows := rows.push (Json.mkObj (levels ++ [
      ("ok", toJson results), ("facts", toJson state.facts),
      ("offers", toJson state.offers), ("used", toJson (state.used.map (·.cert.id)))]))
  unless wRun req.theory {} accepted.toList == some state do
    throw "accepted witness subtrace did not replay"
  return Json.arr rows

def main : IO Unit := do
  let input ← (← IO.getStdin).getLine
  match Json.parse input >>= fromJson? >>= wReplayRequest with
  | .error e => throw (IO.userError e)
  | .ok output => IO.println output.compress
