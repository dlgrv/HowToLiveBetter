package pow_test

import (
	"testing"

	"github.com/dlgrv/HowToLiveBetter/api/internal/pow"
)

func TestSolveVerifyRoundTrip(t *testing.T) {
	id := pow.Issue()
	nonce := pow.Solve(id, 12)
	if err := pow.Verify(id, nonce, 12); err != nil {
		t.Fatalf("valid proof rejected: %v", err)
	}
}

func TestInvalidSolutionRejected(t *testing.T) {
	id := pow.Issue()
	if err := pow.Verify(id, "not-a-solution", 12); err == nil {
		t.Fatal("bad nonce must be rejected")
	}
}

func TestTamperedIdRejected(t *testing.T) {
	id := pow.Issue()
	nonce := pow.Solve(id, 8)
	bad := id[:30] + "ff"
	if err := pow.Verify(bad, nonce, 8); err == nil {
		t.Fatal("tampered id must be rejected")
	}
}

func TestOversizedNonceRejected(t *testing.T) {
	id := pow.Issue()
	big := make([]byte, 200)
	for i := range big {
		big[i] = 'a'
	}
	if err := pow.Verify(id, string(big), 4); err == nil {
		t.Fatal("oversized nonce must be rejected")
	}
}
