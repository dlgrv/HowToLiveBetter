package guest

import (
	"sync"
	"time"
)

type ChallengeStore struct {
	mu     sync.Mutex
	ttl    time.Duration
	now    func() time.Time
	issued map[string]time.Time
	max    int
}

func NewChallengeStore(ttl time.Duration) *ChallengeStore {
	return &ChallengeStore{
		ttl:    ttl,
		now:    time.Now,
		issued: make(map[string]time.Time),
		max:    200_000,
	}
}

func (c *ChallengeStore) SetNow(now func() time.Time) { c.now = now }
func (c *ChallengeStore) SetMaxKeys(n int)            { c.max = n }

func (c *ChallengeStore) Put(id string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	now := c.now()

	for k, t := range c.issued {
		if now.Sub(t) > c.ttl {
			delete(c.issued, k)
		}
	}
	if len(c.issued) >= c.max {
		c.issued = make(map[string]time.Time)
	}
	c.issued[id] = now
}

func (c *ChallengeStore) Consume(id string) bool {
	c.mu.Lock()
	defer c.mu.Unlock()
	t, ok := c.issued[id]
	if !ok {
		return false
	}
	delete(c.issued, id)
	return c.now().Sub(t) <= c.ttl
}
