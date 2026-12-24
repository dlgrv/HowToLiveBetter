package useful_test

import (
	"sync"
	"testing"

	"github.com/dlgrv/HowToLiveBetter/api/internal/authz"
	"github.com/dlgrv/HowToLiveBetter/api/internal/testutil"
	"github.com/dlgrv/HowToLiveBetter/api/internal/useful"
)

func TestToggleIdempotent(t *testing.T) {
	app := testutil.NewApp(t)
	owner := authz.Owner{Kind: authz.KindUser, ID: testutil.MakeUser(t, app, "a@example.com").Id}
	svc := useful.Service{App: app, Salt: "test-salt"}

	r1, err := svc.Toggle(owner, "e1", useful.VoteLike)
	if err != nil {
		t.Fatal(err)
	}
	if r1.Vote != useful.VoteLike || r1.Likes != 1 || r1.Dislikes != 0 {
		t.Fatalf("%+v", r1)
	}
	r2, err := svc.Toggle(owner, "e1", useful.VoteLike)
	if err != nil {
		t.Fatal(err)
	}
	if r2.Vote != useful.VoteLike || r2.Likes != 1 || r2.Dislikes != 0 {
		t.Fatalf("repeat toggle must be a no-op: %+v", r2)
	}
	r3, err := svc.Toggle(owner, "e1", "")
	if err != nil {
		t.Fatal(err)
	}
	if r3.Vote != "" || r3.Likes != 0 || r3.Dislikes != 0 {
		t.Fatalf("clearing must reset: %+v", r3)
	}
}

func TestLikeDisplacesDislike(t *testing.T) {
	app := testutil.NewApp(t)
	owner := authz.Owner{Kind: authz.KindUser, ID: testutil.MakeUser(t, app, "b@example.com").Id}
	svc := useful.Service{App: app, Salt: "test-salt"}

	if _, err := svc.Toggle(owner, "e1", useful.VoteDislike); err != nil {
		t.Fatal(err)
	}
	got, err := svc.Get(owner, "e1")
	if err != nil || got.Vote != useful.VoteDislike || got.Dislikes != 1 || got.Likes != 0 {
		t.Fatalf("%+v err=%v", got, err)
	}
	if _, err := svc.Toggle(owner, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}
	got, err = svc.Get(owner, "e1")
	if err != nil || got.Vote != useful.VoteLike || got.Likes != 1 || got.Dislikes != 0 {
		t.Fatalf("like must displace dislike: %+v err=%v", got, err)
	}
}

func TestTallyCountsBoth(t *testing.T) {
	app := testutil.NewApp(t)
	ownerOf := func(email string) authz.Owner {
		return authz.Owner{Kind: authz.KindUser, ID: testutil.MakeUser(t, app, email).Id}
	}
	u1, u2, u3 := ownerOf("c1@example.com"), ownerOf("c2@example.com"), ownerOf("c3@example.com")
	svc := useful.Service{App: app, Salt: "test-salt"}

	if _, err := svc.Toggle(u1, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}
	if _, err := svc.Toggle(u2, "e1", useful.VoteLike); err != nil {
		t.Fatal(err)
	}
	if _, err := svc.Toggle(u3, "e1", useful.VoteDislike); err != nil {
		t.Fatal(err)
	}
	tl, err := svc.Tally("e1")
	if err != nil || tl.Likes != 2 || tl.Dislikes != 1 {
		t.Fatalf("%+v err=%v", tl, err)
	}
}

func TestToggleInvalidVoteRejected(t *testing.T) {
	app := testutil.NewApp(t)
	owner := authz.Owner{Kind: authz.KindUser, ID: testutil.MakeUser(t, app, "d@example.com").Id}
	svc := useful.Service{App: app, Salt: "test-salt"}
	if _, err := svc.Toggle(owner, "e1", "meh"); err == nil {
		t.Fatal("invalid vote must be rejected")
	}
}

func TestConcurrentTogglesSingleVote(t *testing.T) {
	app := testutil.NewApp(t)
	owner := authz.Owner{Kind: authz.KindUser, ID: testutil.MakeUser(t, app, "e@example.com").Id}
	svc := useful.Service{App: app, Salt: "test-salt"}

	var wg sync.WaitGroup
	errs := make(chan error, 8)
	for i := 0; i < 8; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			_, err := svc.Toggle(owner, "race-1", useful.VoteLike)
			if err != nil {
				errs <- err
			}
		}()
	}
	wg.Wait()
	close(errs)
	for err := range errs {
		t.Fatal(err)
	}
	tl, err := svc.Tally("race-1")
	if err != nil {
		t.Fatal(err)
	}
	if tl.Likes != 1 || tl.Dislikes != 0 {
		t.Fatalf("concurrent toggles want 1 like got %+v", tl)
	}
}
