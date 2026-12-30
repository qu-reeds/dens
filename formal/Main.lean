import Dens
open Dens Lean

structure Request where
  theory : Theory
  budget : Option Nat
  frames : List (List Act)
  deriving FromJson

/-- Record the first layer containing each fact and witness, independently
    of the order and even the existence of the proposed use commands. -/
def heights (u : Theory) (given offers : List String) (budget : Nat) : List (String × Json) := Id.run do
  let mut facts := []
  let mut links := []
  let mut fs := []
  let mut rs := []
  for n in [:budget+1] do
    let count := links.length
    let s := layer u given offers n
    for p in s.facts do
      unless facts.contains p do
        facts := p :: facts
        fs := (p, toJson n) :: fs
    for r in s.used do
      unless links.contains r.cert.id do
        links := r.cert.id :: links
        rs := (r.cert.id, toJson n) :: rs
    if n > 0 && links.length == count then break
  return [("depths", Json.mkObj fs), ("witnesses", Json.mkObj rs)]

/-- Replay a proposed certificate, recording invalid *attempts* separately.
    A failed probe never supplies a premise. The accepted subtrace must
    itself typecheck as a whole from the empty context. -/
def replayRequest (req : Request) : Except String Json := do
  let mut state : State := {}
  let mut given := []
  let mut rows := #[]
  let mut accepted := #[]
  for frame in req.frames do
    let mut results := #[]
    for act in frame do
      let next := step req.theory state act
      results := results.push next.isSome
      if let some t := next then
        if let .give p := act then given := add p given
        accepted := accepted.push act
        state := t
    let levels := match req.budget with
      | none => []
      | some n => heights req.theory given state.offers n
    rows := rows.push (Json.mkObj (levels ++ [
      ("ok", toJson results), ("facts", toJson state.facts),
      ("offers", toJson state.offers), ("used", toJson (state.used.map (·.cert.id)))]))
  unless run req.theory {} accepted.toList == some state do
    throw "accepted subtrace did not replay"
  return Json.arr rows

def main : IO Unit := do
  let input ← (← IO.getStdin).getLine
  match Json.parse input >>= fromJson? >>= replayRequest with
  | .error e => throw (IO.userError e)
  | .ok output => IO.println output.compress
