package pow_test

import (
	"errors"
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

func TestVerifyFixedProof(t *testing.T) {
	// Changing one input does not guarantee rejection. Use known pairs instead.
	const (
		id      = "0123456789abcdef0123456789abcdef"
		otherID = "0123456789abcdef0123456789abcdee"
		nonce   = "1730"
		bits    = 12
	)
	if err := pow.Verify(id, nonce, bits); err != nil {
		t.Fatalf("valid proof rejected: %v", err)
	}
	if err := pow.Verify(id, "1731", bits); !errors.Is(err, pow.ErrInvalid) {
		t.Errorf("changed nonce: got %v, want %v", err, pow.ErrInvalid)
	}
	if err := pow.Verify(otherID, nonce, bits); !errors.Is(err, pow.ErrInvalid) {
		t.Errorf("changed ID: got %v, want %v", err, pow.ErrInvalid)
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
