import Dens
open Dens Lean

structure Request where
  theory : Theory
  frames : List (List Act)
  deriving FromJson

/-- Replay a proposed certificate, recording invalid *attempts* separately.
    A failed probe never supplies a premise. The accepted subtrace must
    itself typecheck as a whole from the empty context. -/
def replayRequest (req : Request) : Except String Json := do
  let mut state : State := {}
  let mut rows := #[]
  let mut accepted := #[]
  for frame in req.frames do
    let mut results := #[]
    for act in frame do
      let next := step req.theory state act
      results := results.push next.isSome
      if let some t := next then
        accepted := accepted.push act
        state := t
    rows := rows.push (Json.mkObj [
      ("ok", toJson results), ("facts", toJson state.facts),
      ("offers", toJson state.offers), ("used", toJson (state.used.map (·.cert.id)))])
  unless run req.theory {} accepted.toList == some state do
    throw "accepted subtrace did not replay"
  return Json.arr rows

def main : IO Unit := do
  let input ← (← IO.getStdin).getLine
  match Json.parse input >>= fromJson? >>= replayRequest with
  | .error e => throw (IO.userError e)
  | .ok output => IO.println output.compress
