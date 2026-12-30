import Dens

open Lean

-- Inspect transitive dependencies, including proofs used through definitions.
run_cmd do
  let env ← getEnv
  let mut n := 0
  for (name, info) in env.constants do
    if (`Dens).isPrefixOf name && info.isTheorem then
      n := n + 1
      for ax in ← collectAxioms name do
        unless [``propext, ``Classical.choice, ``Quot.sound].contains ax do
          throwError "{name} depends on {ax}"
  if n == 0 then throwError "no theorems found"
  logInfo m!"Checked axiom dependencies for {n} theorem declarations under Dens (including generated ones)"
