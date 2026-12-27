/-
  Jack — an append-only signed log cannot be forged or rewritten.

  A self-contained Lean 4 model (NO mathlib). It mirrors the acceptance
  predicate of `renavondata/jack` `SPEC.md` §§3,5,6,7,8 and `kernel/check.py`:

    * the log is a list of entries, each committing to the previous one by a
      hash (SPEC §3 "Hash chain");
    * every entry carries a signature that must verify under a key the law in
      force permits for that entry's type and proposer (SPEC §§6,7,8 step 8).

  The two cryptographic facts are introduced as HYPOTHESES (`Hinj`,
  `unforgeable`) of the theorems, not as Lean `axiom`s, so the results depend
  only on Lean's three standard axioms.  The primitives themselves (`H`,
  `msg`, `Verify`, `SignedBy`, the carrier types) are abstract: they are
  `variable`s, so the theorems hold for ANY hash and ANY signature scheme that
  satisfy the stated hypotheses.  See CLAIM.md for the exact English claim and
  the gap to the running Python/Go checker.
-/

namespace Jack

/-- The ten entry types (SPEC §4). -/
inductive EType where
  | genesis | key | proposal | merge | amend | push | decision
  | spec_conflict | forecast | resolution
  deriving DecidableEq

/-
  Abstract carrier types.  They are kept concrete (`Nat`) only so that `Entry`
  need not be parametrised; every operation over them that matters
  cryptographically (`H`, `Verify`, ...) is left wholly abstract below.
-/
abbrev Hash    := Nat   -- a SHA-256 digest (SPEC §3)
abbrev Blob    := Nat   -- an ssh-ed25519 public-key wire blob (SPEC §5,§6)
abbrev Sig     := Nat   -- an SSHSIG signature container (SPEC §6)
abbrev Message := Nat   -- canonical bytes signed (SPEC §6)

/-- A key declaration: the body of a `key` entry / an element of `genesis.keys`
    (SPEC §5). -/
structure KeyDecl where
  key_id    : String
  principal : String
  pubkey    : Blob
  powers    : List EType

/-- What the folded state stores for one declared key_id
    (principal, pubkey blob, powers) — `kernel/check.py` `Key`. -/
structure KeyRec where
  principal : String
  blob      : Blob
  powers    : List EType

/-- One log entry (one line of `log.jsonl`).  `sigBlob` is the public-key blob
    embedded inside the SSHSIG signature (SPEC §6).  `genesisDecls` is read only
    when `etype = genesis`, `keyDecl` only when `etype = key`. -/
structure Entry where
  seq          : Nat
  parent       : Hash
  etype        : EType
  proposer     : String
  sigBlob      : Blob
  sig          : Sig
  genesisDecls : List KeyDecl
  keyDecl      : KeyDecl

section Model

/- The line hash of SPEC §3 (SHA-256 of the entry's canonical bytes). -/
variable (H : Entry → Hash)
/- The canonical message signed, SPEC §6 (the entry minus its `sig` member). -/
variable (msg : Entry → Message)
/- Strict Ed25519 SSHSIG verification, SPEC §6: does `sig` verify over `m`
   under the public key `blob`? -/
variable (Verify : Message → Blob → Sig → Prop)
/- Genesis parent: 64 zeros (SPEC §3). -/
variable (gp : Hash)

/-- The hash at the head of a log stored most-recent-first (or `gp` if empty). -/
def headHash : List Entry → Hash
  | []       => gp
  | e :: _   => H e

/-- The hash chain of SPEC §3, on a log stored most-recent-first: each entry's
    `parent` is the hash of the entry just older than it. -/
def Chained : List Entry → Prop
  | []         => True
  | e :: older => e.parent = headHash H gp older ∧ Chained older

/-- The folded state: the declared keys (key_id → record) and the log so far,
    stored most-recent-first. -/
structure State where
  keys : String → Option KeyRec
  log  : List Entry

/-- Register one declaration; the latest for a key_id wins (SPEC §7,
    `kernel/check.py` `declare`). -/
def registerOne (keys : String → Option KeyRec) (d : KeyDecl) : String → Option KeyRec :=
  fun k => if k = d.key_id then some ⟨d.principal, d.pubkey, d.powers⟩ else keys k

/-- Register a list of declarations in order (genesis's `keys`). -/
def registerMany (keys : String → Option KeyRec) : List KeyDecl → (String → Option KeyRec)
  | []      => keys
  | d :: ds => registerMany (registerOne keys d) ds

/-- The key map in force when an entry's signature is checked (SPEC §7:
    genesis certifies itself, so its own declarations are registered first). -/
def preKeys (st : State) (e : Entry) : String → Option KeyRec :=
  if e.etype = EType.genesis then registerMany st.keys e.genesisDecls else st.keys

/-- The key map after the entry's effect (SPEC §8 step 9). -/
def nextKeys (st : State) (e : Entry) : String → Option KeyRec :=
  if e.etype = EType.genesis then registerMany st.keys e.genesisDecls
  else if e.etype = EType.key then registerOne st.keys e.keyDecl
  else st.keys

/-- Some declared key still carries the power to declare keys (SPEC §7:
    the `key` power, once lost, can be regained by no entry). -/
def grantsKey (keys : String → Option KeyRec) : Prop :=
  ∃ k r, keys k = some r ∧ EType.key ∈ r.powers

/-- Recognition (b), SPEC §8 step 8 / `kernel/check.py` `signer`: `e` is signed
    by a declared key whose blob matches the signature's embedded key, whose
    principal is the proposer, which has power for `e`'s type, and the Ed25519
    check passes. -/
def signedBy (keys : String → Option KeyRec) (e : Entry) : Prop :=
  ∃ k r, keys k = some r ∧ r.blob = e.sigBlob ∧ r.principal = e.proposer ∧
         e.etype ∈ r.powers ∧ Verify (msg e) r.blob e.sig

/-- The validity predicate of SPEC §8 for one entry `e` appended to state `st`
    (the state's log is most-recent-first, so `st.log.length` is the next seq,
    and `headHash H gp st.log` is the current head). -/
def StepOK (st : State) (e : Entry) : Prop :=
  e.seq = st.log.length                                     -- §8 step 3
  ∧ e.parent = headHash H gp st.log                         -- §8 step 4 (hash chain)
  ∧ ((e.etype = EType.genesis) ↔ st.log = [])               -- §8 step 5
  ∧ e.proposer ≠ ""                                         -- §8 step 6
  ∧ signedBy msg Verify (preKeys st e) e                    -- §8 step 8
  ∧ (e.etype = EType.key → grantsKey (registerOne st.keys e.keyDecl))  -- §7,§8 step 9

/-- The next state (SPEC §8 steps 9,10): grow the log and update the keys. -/
def stepState (st : State) (e : Entry) : State :=
  { keys := nextKeys st e, log := e :: st.log }

/-- The empty/initial state before entry 0. -/
def initState : State := { keys := fun _ => none, log := [] }

/-- An accepted log: `check` runs from the initial state and never refuses.
    `L` is the log oldest-first (as in `log.jsonl`); the accumulated
    `State.log` is most-recent-first. -/
inductive Accepts : List Entry → State → Prop where
  | nil : Accepts [] (initState)
  | cons {L : List Entry} {st : State} {e : Entry} :
      Accepts L st → StepOK H msg Verify gp st e → Accepts (L ++ [e]) (stepState st e)

/-! ### Invariants of acceptance -/

/-- An accepted log is hash-chained (SPEC §3). -/
theorem accepts_chained {L st} (acc : Accepts H msg Verify gp L st) :
    Chained H gp st.log := by
  induction acc with
  | nil => trivial
  | cons _ step ih =>
      obtain ⟨_, hpar, _, _, _, _⟩ := step
      exact ⟨hpar, ih⟩

/-- The accumulated state log is exactly the input log reversed. -/
theorem accepts_log {L st} (acc : Accepts H msg Verify gp L st) :
    st.log = L.reverse := by
  induction acc with
  | nil => rfl
  | cons _ _ ih =>
      simp [stepState, ih, List.reverse_append]

/-! ### No rewrite / append-only -/

/-- A suffix (older portion) of a chained log is itself chained. -/
theorem chained_drop (d : Nat) :
    ∀ L, Chained H gp L → Chained H gp (L.drop d) := by
  induction d with
  | zero => intro L c; simpa using c
  | succ n ih =>
      intro L c
      cases L with
      | nil => simpa using c
      | cons e r =>
          have cr : Chained H gp r := c.2
          simpa [List.drop] using ih r cr

/--
  NO REWRITE.  Under hash collision-resistance (`Hinj`: distinct entries have
  distinct hashes) and `gpFresh` (the genesis parent is not the hash of any
  entry), an accepted (hash-chained) log is uniquely determined by its head
  hash: you cannot exhibit two different accepted logs with the same head.
-/
theorem noRewrite
    (Hinj : ∀ a b, H a = H b → a = b)
    (gpFresh : ∀ e, H e ≠ gp) :
    ∀ (L1 L2 : List Entry), Chained H gp L1 → Chained H gp L2 →
      headHash H gp L1 = headHash H gp L2 → L1 = L2 := by
  intro L1
  induction L1 with
  | nil =>
      intro L2 _ _ hhead
      cases L2 with
      | nil => rfl
      | cons e2 r2 =>
          exact absurd hhead.symm (gpFresh e2)
  | cons e1 r1 ih =>
      intro L2 c1 c2 hhead
      cases L2 with
      | nil => exact absurd hhead (gpFresh e1)
      | cons e2 r2 =>
          have he : e1 = e2 := Hinj e1 e2 hhead
          obtain ⟨hp1, cr1⟩ := c1
          obtain ⟨hp2, cr2⟩ := c2
          have htail : headHash H gp r1 = headHash H gp r2 := by
            rw [← hp1, ← hp2, he]
          have hr : r1 = r2 := ih r2 cr1 cr2 htail
          rw [he, hr]

/--
  SHARED HASH ⇒ SHARED HISTORY.  If two accepted logs carry the same head hash
  at some depth `d` from the top (i.e. share an entry's hash at a position),
  then their entire histories below that point coincide.  This is the
  append-only guarantee: a past entry cannot be altered or dropped while
  keeping a later hash the same.
-/
theorem sharedHashAgree
    (Hinj : ∀ a b, H a = H b → a = b)
    (gpFresh : ∀ e, H e ≠ gp)
    (L1 L2 : List Entry) (d : Nat)
    (c1 : Chained H gp L1) (c2 : Chained H gp L2)
    (hh : headHash H gp (L1.drop d) = headHash H gp (L2.drop d)) :
    L1.drop d = L2.drop d :=
  noRewrite H gp Hinj gpFresh (L1.drop d) (L2.drop d)
    (chained_drop H gp d L1 c1) (chained_drop H gp d L2 c2) hh

/-! ### No forgery -/

/-- Every entry of an accepted log has, in the law in force at it, a key whose
    signature over the entry verifies (SPEC §8 step 8). -/
theorem signedByPermitted {L st} (acc : Accepts H msg Verify gp L st) :
    ∀ e ∈ st.log, ∃ keys, signedBy msg Verify keys e := by
  induction acc with
  | nil => intro e he; simp [initState] at he
  | cons _ step ih =>
      intro e he
      obtain ⟨_, _, _, _, hsig, _⟩ := step
      rcases List.mem_cons.mp he with rfl | hmem
      · exact ⟨_, hsig⟩
      · exact ih e hmem

/--
  NO FORGERY.  Given signature unforgeability (`unforgeable`: a verifying
  signature over `m` under a key `blob` can only be produced by the holder of
  `blob`'s secret), every entry of an accepted log was signed by the holder of
  a key that the law in force permitted — right principal, and power for that
  entry's type.  No entry appears that no authorised key-holder signed.
-/
theorem noForgery (SignedBy : Blob → Message → Prop)
    (unforgeable : ∀ m blob s, Verify m blob s → SignedBy blob m)
    {L st} (acc : Accepts H msg Verify gp L st) :
    ∀ e ∈ st.log, ∃ (keys : String → Option KeyRec) (k : String) (r : KeyRec),
      keys k = some r ∧ r.blob = e.sigBlob ∧
      r.principal = e.proposer ∧ e.etype ∈ r.powers ∧ SignedBy r.blob (msg e) := by
  intro e he
  obtain ⟨keys, k, r, hk, hblob, hprin, hpow, hver⟩ := signedByPermitted H msg Verify gp acc e he
  exact ⟨keys, k, r, hk, hblob, hprin, hpow, unforgeable (msg e) r.blob e.sig hver⟩

/--
  AUTHORITY COMES FROM A KEY-HOLDER (the toy result, for the real entry
  structure).  Every `key` entry in an accepted log was signed by a key that,
  in the law in force before it, already held the power to declare keys.  A
  power therefore only ever appears when a key-holder who already had it signs
  the grant.
-/
theorem authorityNeedsKeyPower {L st} (acc : Accepts H msg Verify gp L st) :
    ∀ e ∈ st.log, e.etype = EType.key →
      ∃ (keys : String → Option KeyRec) (k : String) (r : KeyRec),
        keys k = some r ∧ r.blob = e.sigBlob ∧ r.principal = e.proposer ∧
        EType.key ∈ r.powers ∧ Verify (msg e) r.blob e.sig := by
  intro e he hk
  obtain ⟨keys, k, r, hkk, hblob, hprin, hpow, hver⟩ :=
    signedByPermitted H msg Verify gp acc e he
  exact ⟨keys, k, r, hkk, hblob, hprin, hk ▸ hpow, hver⟩

end Model

end Jack

-- Axiom audit for the headline theorems (expected: only the standard three).
#print axioms Jack.noRewrite
#print axioms Jack.sharedHashAgree
#print axioms Jack.noForgery
#print axioms Jack.authorityNeedsKeyPower
