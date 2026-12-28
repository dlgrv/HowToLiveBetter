package ratelimit_test

import (
	"testing"
	"time"

	"github.com/dlgrv/HowToLiveBetter/api/internal/ratelimit"
)

func TestAllowWithinLimit(t *testing.T) {
	n := 0
	l := ratelimit.New(3, time.Hour)
	l.SetNow(func() time.Time { n++; return time.Unix(1_000_000, 0).Add(time.Duration(n) * time.Second) })

	for i := 0; i < 3; i++ {
		if !l.Allow("k") {
			t.Fatalf("hit %d must be allowed", i+1)
		}
	}
	if l.Allow("k") {
		t.Fatal("4th hit must be blocked")
	}
	if !l.Allow("other") {
		t.Fatal("independent key must be allowed")
	}
}

func TestSlidingWindowReopens(t *testing.T) {
	base := time.Unix(1_000_000, 0)
	cur := base
	l := ratelimit.New(2, time.Minute)
	l.SetNow(func() time.Time { return cur })

	l.Allow("k")
	l.Allow("k")
	if l.Allow("k") {
		t.Fatal("must be blocked inside window")
	}
	cur = base.Add(2 * time.Minute)
	if !l.Allow("k") {
		t.Fatal("must be allowed after window slides")
	}
}

func TestDisabledLimiterAllowsAll(t *testing.T) {
	l := ratelimit.New(0, time.Minute)
	for i := 0; i < 100; i++ {
		if !l.Allow("k") {
			t.Fatal("disabled limiter must allow")
		}
	}
}

func TestMemoryBoundDropsWindows(t *testing.T) {
	l := ratelimit.New(1, time.Hour)
	l.SetMaxKeys(5)
	for i := 0; i < 100; i++ {
		l.Allow(string(rune('a'+i%26)) + string(rune('a'+i/26)))
	}

	if !l.Allow("fresh") {
		t.Fatal("must allow after table drop")
	}
}
