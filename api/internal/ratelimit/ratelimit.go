package ratelimit

import (
	"sync"
	"time"
)

type Limiter struct {
	mu     sync.Mutex
	limit  int
	window time.Duration
	hits   map[string][]time.Time
	maxKey int
	now    func() time.Time
}

func New(limit int, window time.Duration) *Limiter {
	if limit <= 0 || window <= 0 {
		return &Limiter{limit: 0, window: 0, hits: map[string][]time.Time{}, now: time.Now}
	}
	return &Limiter{
		limit:  limit,
		window: window,
		hits:   make(map[string][]time.Time),
		maxKey: 100_000,
		now:    time.Now,
	}
}

func (l *Limiter) Allow(key string) bool {
	if l.limit <= 0 {
		return true
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	now := l.now()
	cut := now.Add(-l.window)

	hits := l.hits[key][:0]
	for _, t := range l.hits[key] {
		if t.After(cut) {
			hits = append(hits, t)
		}
	}
	if len(hits) >= l.limit {
		l.hits[key] = hits
		return false
	}
	l.hits[key] = append(hits, now)

	if len(l.hits) > l.maxKey {
		l.evictHalfLocked()
	}
	return true
}

func (l *Limiter) evictHalfLocked() {
	drop := len(l.hits) / 2
	for k := range l.hits {
		if drop == 0 {
			break
		}
		delete(l.hits, k)
		drop--
	}
}

func (l *Limiter) SetNow(now func() time.Time) { l.now = now }

func (l *Limiter) SetMaxKeys(n int) { l.maxKey = n }
