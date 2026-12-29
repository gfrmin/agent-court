package main

// A fast, parallel re-implementation of the jack validity predicate.
//
// It gives the same verdict (accept/reject and reason code) as
// kernel/check.py on the real log and on altered copies. The per-entry work
// that dominates cost -- canonical-JSON parsing, SSHSIG parsing and the
// Ed25519 verification -- is line-local (depends only on the entry's own
// bytes), so it is computed for all entries in parallel across the cores.
// The cheap, order-sensitive state fold (hash chain, key lookup, powers,
// declarations, charter/push/forecast effects) then runs sequentially and
// reuses the precomputed results, returning at the first refusal.
//
// Ed25519 verification uses Go's crypto/ed25519, whose Verify is the same
// strict cofactorless predicate the Python kernel implements (S < L, canonical
// A and R, [S]B == R + [k]A). The small-order / non-canonical "weak key"
// rejection that the Python kernel applies at key *declaration* time is kept
// here as weakKey() (weakkey.go) and run in the sequential fold.

import (
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"regexp"
	"runtime"
	"strconv"
	"sync"
	"time"
)

var types = []string{"genesis", "key", "proposal", "merge", "amend", "push",
	"decision", "spec_conflict", "forecast", "resolution"}

var typeSet = func() map[string]bool {
	m := map[string]bool{}
	for _, t := range types {
		m[t] = true
	}
	return m
}()

var (
	reHex64    = regexp.MustCompile(`^[0-9a-f]{64}$`)
	reHex40    = regexp.MustCompile(`^[0-9a-f]{40}$`)
	reTS       = regexp.MustCompile(`^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$`)
	reIdent    = regexp.MustCompile(`^[a-z0-9_-]{1,64}$`)
	reBase64   = regexp.MustCompile(`^[A-Za-z0-9+/]+={0,2}$`)
	reAmendID  = regexp.MustCompile(`^[A-Z][0-9]{1,3}$`)
	reDecision = regexp.MustCompile(`^(veto|promote|budget|grant|transmute|fix)$`)
)

// Verdict mirrors §9's CLI contract.
type Verdict struct {
	OK      bool    `json:"ok"`
	Entries *int    `json:"entries,omitempty"`
	Seq     *int    `json:"seq,omitempty"`
	Reason  *string `json:"reason,omitempty"`
	Detail  *string `json:"detail,omitempty"`
}

func accept(n int) Verdict { return Verdict{OK: true, Entries: &n} }
func reject(seq int, reason, detail string) Verdict {
	return Verdict{OK: false, Seq: &seq, Reason: &reason, Detail: &detail}
}

// pre holds the line-local analysis of one entry.
type pre struct {
	// Stage 1: decode/parse. If set, no further fields are valid.
	parseErr string // "malformed_json" | "not_canonical" | ""
	e        object

	// Stage 2: top-level shape.
	shapeErr bool

	// Entry fields (valid once shapeErr is false).
	seq      int64
	parent   string
	ts       string
	typ      string
	proposer string
	body     object

	// Stage 7: line-local body schema (incl. forecast resolves_by < ts).
	bodySchemaErr bool

	// Genesis key declarations (parsed for the sequential declare).
	decls []keyDecl

	// Stage 8: SSHSIG container and Ed25519 verification.
	sigParseOK bool
	sigBlob    []byte // 51-byte wire blob, matched against declared keys
	verifyOK   bool

	lineHash string // sha256 hex of the raw line, for the chain
}

type keyDecl struct {
	keyID, principal string
	blob             []byte // 51-byte wire blob
	powers           []string
}

// analyze performs all line-local checks for one entry.
func analyze(line []byte) pre {
	var p pre
	h := sha256.Sum256(line)
	p.lineHash = hex.EncodeToString(h[:])

	obj, perr := parseCanonical(line)
	if perr != "" {
		p.parseErr = perr
		return p
	}
	p.e = obj

	if !shapeOK(obj) {
		p.shapeErr = true
		return p
	}
	p.seq = int64(obj["seq"].(jsonInteger))
	p.parent = obj["parent"].(string)
	p.ts = obj["ts"].(string)
	p.typ = obj["type"].(string)
	p.proposer = obj["proposer"].(string)
	p.body = obj["body"].(object)

	// Stage 7 line-local body schema.
	if !bodyOK(p.typ, p.body) {
		p.bodySchemaErr = true
	} else if p.typ == "forecast" {
		if rb, ok := p.body["resolves_by"].(string); ok && rb < p.ts {
			p.bodySchemaErr = true
		}
	}
	if !p.bodySchemaErr {
		if p.typ == "genesis" {
			for _, d := range p.body["keys"].([]any) {
				p.decls = append(p.decls, parseDecl(d.(object)))
			}
		} else if p.typ == "key" {
			p.decls = append(p.decls, parseDecl(p.body))
		}
	}

	// Stage 8 line-local: SSHSIG parse + Ed25519 verify (the hot path).
	sigStr, _ := obj["sig"].(string)
	sc, ok := parseSignature(sigStr)
	if ok {
		p.sigParseOK = true
		p.sigBlob = sc.blob
		// Message = canonical(entry without "sig"), as signed.
		noSig := object{}
		for k, v := range obj {
			if k != "sig" {
				noSig[k] = v
			}
		}
		p.verifyOK = ed25519.Verify(sc.public, signedData(canonical(noSig)), sc.signature)
	}
	return p
}

func parseDecl(d object) keyDecl {
	kd := keyDecl{}
	kd.keyID, _ = d["key_id"].(string)
	kd.principal, _ = d["principal"].(string)
	if pk, ok := d["pubkey"].(string); ok {
		if blob, _, valid := parsePublicText(pk); valid {
			kd.blob = blob
		}
	}
	for _, pw := range d["powers"].([]any) {
		if s, ok := pw.(string); ok {
			kd.powers = append(kd.powers, s)
		}
	}
	return kd
}

// ---- schema helpers (ports of kernel/log.py) ----

func shapeOK(e object) bool {
	top := []string{"seq", "parent", "ts", "type", "proposer", "body", "sig"}
	if len(e) != len(top) {
		return false
	}
	for _, k := range top {
		if _, ok := e[k]; !ok {
			return false
		}
	}
	return isUint(e["seq"]) &&
		isStr(e["parent"], reHex64) &&
		isInstant(e["ts"]) &&
		isType(e["type"]) &&
		isString(e["proposer"]) &&
		isObject(e["body"]) &&
		isStr(e["sig"], reBase64)
}

func isString(v any) bool { _, ok := v.(string); return ok }
func isObject(v any) bool { _, ok := v.(object); return ok }
func isUint(v any) bool   { n, ok := v.(jsonInteger); return ok && n >= 0 }
func isInt(v any) bool    { _, ok := v.(jsonInteger); return ok } // _is_int: any integer
func isStr(v any, re *regexp.Regexp) bool {
	s, ok := v.(string)
	return ok && re.MatchString(s)
}
func isType(v any) bool { s, ok := v.(string); return ok && typeSet[s] }

func isNonempty(v any) bool { s, ok := v.(string); return ok && len(s) >= 1 }

func isInstant(v any) bool {
	s, ok := v.(string)
	if !ok || !reTS.MatchString(s) {
		return false
	}
	y, _ := strconv.Atoi(s[0:4])
	mo, _ := strconv.Atoi(s[5:7])
	d, _ := strconv.Atoi(s[8:10])
	hh, _ := strconv.Atoi(s[11:13])
	mi, _ := strconv.Atoi(s[14:16])
	ss, _ := strconv.Atoi(s[17:19])
	if mo < 1 || mo > 12 || d < 1 || hh > 23 || mi > 59 || ss > 59 {
		return false
	}
	t := time.Date(y, time.Month(mo), d, hh, mi, ss, 0, time.UTC)
	return t.Year() == y && int(t.Month()) == mo && t.Day() == d
}

func keyDeclOK(d any) bool {
	m, ok := d.(object)
	if !ok {
		return false
	}
	// Exactly the four KEY_FIELDS.
	if len(m) != 4 {
		return false
	}
	for _, k := range []string{"key_id", "principal", "pubkey", "powers"} {
		if _, ok := m[k]; !ok {
			return false
		}
	}
	if !isStr(m["key_id"], reIdent) || !isNonempty(m["principal"]) {
		return false
	}
	pk, ok := m["pubkey"].(string)
	if !ok {
		return false
	}
	if _, _, valid := parsePublicText(pk); !valid {
		return false
	}
	powers, ok := m["powers"].([]any)
	if !ok {
		return false
	}
	for _, pw := range powers {
		if !isType(pw) {
			return false
		}
	}
	return true
}

func bodyOK(typ string, b object) bool {
	switch typ {
	case "genesis":
		if !isStr(b["charter"], reHex64) || !isStr(b["checker"], reHex64) {
			return false
		}
		ks, ok := b["keys"].([]any)
		if !ok {
			return false
		}
		for _, d := range ks {
			if !keyDeclOK(d) {
				return false
			}
		}
		return true
	case "key":
		return keyDeclOK(b)
	case "proposal":
		return isString(b["title"]) && isStr(b["commit"], reHex40)
	case "merge":
		return isUint(b["proposal"]) && isStr(b["commit"], reHex40) && isStr(b["checker"], reHex64)
	case "amend":
		return isStr(b["id"], reAmendID) && isStr(b["charter"], reHex64) && isInt(b["activate_at"])
	case "push":
		return isStr(b["digest"], reHex64) && isStr(b["review"], reHex64)
	case "decision":
		return isStr(b["kind"], reDecision) && isNonempty(b["subject"])
	case "spec_conflict":
		return isNonempty(b["section"]) && isNonempty(b["text"])
	case "forecast":
		p, ok := b["p"].(jsonInteger)
		return isNonempty(b["claim"]) && ok && p >= 1 && p <= 999 && isInstant(b["resolves_by"])
	case "resolution":
		o, ok := b["outcome"].(jsonInteger)
		return isUint(b["forecast"]) && ok && (o == 0 || o == 1) && isNonempty(b["evidence"])
	}
	return false
}

// ---- sequential fold ----

type key struct {
	principal string
	blob      string // 51-byte wire blob as string
	powers    map[string]bool
}

type state struct {
	head       string
	keys       map[string]key    // key_id -> key
	owners     map[string]string // blob -> key_id (life of the log)
	amendIDs   map[string]bool
	transmuted map[string]bool
	forecasts  map[int64]string // seq -> proposer
	resolved   map[int64]bool
	prevTS     string
	hasPrevTS  bool
}

// declare applies a key declaration; returns refusal reason or "".
func (s *state) declare(d keyDecl) string {
	if d.blob == nil || weakKey(d.blob[len(d.blob)-32:]) {
		return "bad_key"
	}
	if o, ok := s.owners[string(d.blob)]; ok && o != d.keyID {
		return "bad_key"
	}
	pw := map[string]bool{}
	for _, p := range d.powers {
		pw[p] = true
	}
	s.keys[d.keyID] = key{d.principal, string(d.blob), pw}
	s.owners[string(d.blob)] = d.keyID
	return ""
}

// Check runs the full predicate over the pre-analyzed entries.
func Check(pres []pre) Verdict {
	s := &state{
		head:       "0000000000000000000000000000000000000000000000000000000000000000",
		keys:       map[string]key{},
		owners:     map[string]string{},
		amendIDs:   map[string]bool{},
		transmuted: map[string]bool{},
		forecasts:  map[int64]string{},
		resolved:   map[int64]bool{},
	}
	for i, p := range pres {
		// 1. decode/parse.
		if p.parseErr != "" {
			return reject(i, p.parseErr, "")
		}
		// 2. shape.
		if p.shapeErr {
			return reject(i, "schema", "shape")
		}
		// 2a. timestamp does not decrease (genesis exempt).
		if s.hasPrevTS && p.ts < s.prevTS {
			return reject(i, "ts_decreased", "")
		}
		// 3. seq.
		if p.seq != int64(i) {
			return reject(i, "bad_seq", "")
		}
		// 4. parent.
		if p.parent != s.head {
			return reject(i, "parent_mismatch", "")
		}
		// 5. genesis placement.
		if (p.typ == "genesis") != (i == 0) {
			return reject(i, "genesis_misplaced", "")
		}
		// 6. proposer.
		if p.proposer == "" {
			return reject(i, "no_proposer", "")
		}
		// 7. body schema + type-specific schema.
		if p.bodySchemaErr {
			return reject(i, "schema", "body")
		}
		if p.typ == "amend" {
			act := int64(p.body["activate_at"].(jsonInteger))
			id := p.body["id"].(string)
			if act <= int64(i) || s.amendIDs[id] {
				return reject(i, "schema", "amend")
			}
		}
		if p.typ == "resolution" {
			f := int64(p.body["forecast"].(jsonInteger))
			if _, ok := s.forecasts[f]; !ok || s.resolved[f] {
				return reject(i, "schema", "resolution")
			}
		}
		if p.typ == "genesis" {
			for _, d := range p.decls {
				if r := s.declare(d); r != "" {
					return reject(i, r, "")
				}
			}
		}
		// 8. signature: container, key lookup, principal, power, Ed25519.
		if !p.sigParseOK {
			return reject(i, "bad_signature", "sshsig")
		}
		keyID := ""
		blobStr := string(p.sigBlob)
		for kid, kd := range s.keys {
			if kd.blob == blobStr {
				keyID = kid
				break
			}
		}
		if keyID == "" {
			return reject(i, "unknown_key", "")
		}
		if s.keys[keyID].principal != p.proposer {
			return reject(i, "proposer_mismatch", "")
		}
		if !s.keys[keyID].powers[p.typ] {
			return reject(i, "no_power", "")
		}
		if !p.verifyOK {
			return reject(i, "bad_signature", "")
		}
		// 8a. self-judged resolution.
		if p.typ == "resolution" {
			f := int64(p.body["forecast"].(jsonInteger))
			if s.forecasts[f] == p.proposer {
				return reject(i, "self_judged", "")
			}
		}
		// 9. effects.
		if p.typ == "key" {
			if r := s.declare(p.decls[0]); r != "" {
				return reject(i, r, "")
			}
			hasKeyPower := false
			for _, kd := range s.keys {
				if kd.powers["key"] {
					hasKeyPower = true
					break
				}
			}
			if !hasKeyPower {
				return reject(i, "bad_key", "last key power lost")
			}
		}
		switch p.typ {
		case "amend":
			s.amendIDs[p.body["id"].(string)] = true
		case "decision":
			if p.body["kind"].(string) == "transmute" {
				s.transmuted[p.body["subject"].(string)] = true
			}
		case "forecast":
			s.forecasts[p.seq] = p.proposer
		case "resolution":
			s.resolved[int64(p.body["forecast"].(jsonInteger))] = true
		}
		s.prevTS = p.ts
		s.hasPrevTS = true
		// 10. advance the head.
		s.head = p.lineHash
	}
	return accept(len(pres))
}

// splitLines mirrors kernel/check.read_lines: split on '\n', drop a trailing
// empty line.
func splitLines(data []byte) [][]byte {
	var lines [][]byte
	start := 0
	for i := 0; i < len(data); i++ {
		if data[i] == '\n' {
			lines = append(lines, data[start:i])
			start = i + 1
		}
	}
	if start < len(data) {
		lines = append(lines, data[start:])
	}
	return lines
}

// Analyze runs the line-local analysis of every entry in parallel.
func Analyze(lines [][]byte) []pre {
	pres := make([]pre, len(lines))
	workers := runtime.NumCPU()
	if workers > len(lines) {
		workers = len(lines)
	}
	if workers < 1 {
		workers = 1
	}
	var wg sync.WaitGroup
	next := make(chan int, workers)
	go func() {
		for i := range lines {
			next <- i
		}
		close(next)
	}()
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := range next {
				pres[i] = analyze(lines[i])
			}
		}()
	}
	wg.Wait()
	return pres
}
