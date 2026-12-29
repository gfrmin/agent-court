// Command jackfast is a fast checker for the jack append-only signed log.
// It prints exactly one JSON verdict (SPEC.md §9) and exits 0 (ok), 1
// (refused) or 2 (usage / I/O error).
package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "usage: jackfast <log.jsonl>")
		os.Exit(2)
	}
	data, err := os.ReadFile(os.Args[1])
	if err != nil {
		fmt.Fprintf(os.Stderr, "cannot read %s: %v\n", os.Args[1], err)
		os.Exit(2)
	}
	lines := splitLines(data)
	verdict := Check(Analyze(lines))
	out, _ := json.Marshal(verdict)
	fmt.Println(string(out))
	if verdict.OK {
		os.Exit(0)
	}
	os.Exit(1)
}
